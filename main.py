from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List, Optional
import json

from database import SessionLocal, SearchHistory, Bookmark, engine, Base
from deribit_fetcher import DeribitFetcher
from screener import OptionScreener
from trajectory import TrajectoryGenerator
from implied_vol import implied_volatility
from volatility_surface import build_smile, smile_interpolator

# Create all tables if they don't exist
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Crypto Options Analyzer API")

# Allow CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For production, restrict to actual frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Pydantic Models ---

class ScreenerRequest(BaseModel):
    ticker: str
    target_price: float
    investment_amount: float
    target_days: Optional[int] = None
    is_crypto: bool = True

class TrajectoryRequest(BaseModel):
    ticker: str
    strike: float
    expiry: str
    investment_amount: float
    option_type: str = 'call'
    purchase_price: Optional[float] = None # If manual
    current_price: Optional[float] = None
    volatility: Optional[float] = None
    
class BookmarkCreate(BaseModel):
    ticker: str
    strike: float
    expiry: str
    option_type: str
    notes: Optional[str] = None

# --- API Endpoints ---

@app.get("/api/expirations")
def get_expirations(currency: str = "BTC"):
    fetcher = DeribitFetcher(currency)
    return {"expirations": fetcher.get_expirations()}

@app.post("/api/screen")
def run_screener(req: ScreenerRequest, db: Session = Depends(get_db)):
    if req.is_crypto:
        fetcher = DeribitFetcher(req.ticker)
        current_price = fetcher.get_current_price()
        vol = fetcher.get_historical_volatility()
        r = 0.05 # Crypto risk-free rate proxy
        
        expirations = fetcher.get_expirations()
        if not expirations:
            raise HTTPException(status_code=404, detail="No expirations found")
            
        screener = OptionScreener(current_price, req.target_price, req.investment_amount, r, vol)
        
        all_results = []
        import pandas as pd
        
        # Analyze next 4 expirations to save API calls
        for exp in expirations[:4]:
            calls, _ = fetcher.get_option_chain(exp)
            if not calls.empty:
                # Filter valid
                calls = calls[(calls['ask'] > 0)]
                res = screener.evaluate_calls(calls, exp, req.target_days)
                all_results.append(res)
                
        if all_results:
            final_df = pd.concat(all_results, ignore_index=True)
            final_df = final_df[final_df['projected_roi_pct'] > 0]
            final_df = final_df.sort_values(by='projected_roi_pct', ascending=False)
            
            top_results = final_df.head(100).to_dict(orient="records")
            
            # Save to History (we can still save top 10 in the DB to save space)
            history_entry = SearchHistory(
                ticker=req.ticker,
                target_price=req.target_price,
                investment_amount=req.investment_amount,
                target_days=req.target_days,
                is_crypto=req.is_crypto,
                top_results_json=top_results[:10]
            )
            db.add(history_entry)
            db.commit()
            
            return {
                "current_price": current_price,
                "volatility": vol,
                "results": top_results
            }
        else:
            return {"results": [], "message": "No profitable options found."}
    else:
        raise HTTPException(status_code=400, detail="Only crypto is supported via API currently.")

@app.post("/api/trajectory")
def generate_trajectory(req: TrajectoryRequest):
    current_price = req.current_price
    vol = req.volatility
    purchase_price = req.purchase_price
    r = 0.05
    
    # If parameters missing, fetch them
    if current_price is None or vol is None or purchase_price is None:
        fetcher = DeribitFetcher(req.ticker)
        if current_price is None:
            current_price = fetcher.get_current_price()
        if vol is None:
            vol = fetcher.get_historical_volatility()
            
        if purchase_price is None:
            calls, puts = fetcher.get_option_chain(req.expiry)
            chain = calls if req.option_type == 'call' else puts
            if not chain.empty:
                opt = chain[chain['strike'] == req.strike]
                if not opt.empty:
                    purchase_price = opt['ask'].iloc[0]
                    
    if purchase_price is None or purchase_price <= 0:
        raise HTTPException(status_code=400, detail="Invalid purchase price for trajectory")
        
    generator = TrajectoryGenerator(
        current_price=current_price,
        strike=req.strike,
        purchase_price=purchase_price,
        investment_amount=req.investment_amount,
        expiration_date=req.expiry,
        r=r,
        sigma=vol,
        is_call=(req.option_type == 'call')
    )
    
    scenarios = [
        current_price * 0.8,
        current_price * 0.9,
        current_price,
        current_price * 1.1,
        current_price * 1.2
    ]
    
    df = generator.generate_data(scenarios)
    # Convert DataFrame to JSON friendly format
    data = df.to_dict(orient="records")
    return {"trajectory": data, "scenarios": scenarios}

class ChainRequest(BaseModel):
    ticker: str
    expiry: str

@app.post("/api/chain")
def get_chain_data(req: ChainRequest):
    fetcher = DeribitFetcher(req.ticker)
    current_price = fetcher.get_current_price()
    vol = fetcher.get_historical_volatility()
    r = 0.05
    
    calls, puts = fetcher.get_option_chain(req.expiry)
    if calls.empty and puts.empty:
        return {"current_price": current_price, "volatility": vol, "calls": [], "puts": []}
        
    import pandas as pd
    from black_scholes import BlackScholesModel
    from datetime import datetime
    
    T = (datetime.strptime(req.expiry, "%Y-%m-%d") - datetime.now()).days / 365.0
    if T <= 0:
        T = 1e-5
        
    def calc_greeks(row, is_call):
        # Solve per-contract IV from the actual quoted price, rather than trusting
        # Deribit's own reported field or a single flat market-wide vol. Falls back
        # to Deribit's reported IV, then the flat DVOL, if the solve fails (e.g.
        # stale/crossed quote outside no-arbitrage bounds).
        market_price = row.get('ask') if row.get('ask', 0) > 0 else row.get('lastPrice', 0)
        is_liquid = (row.get('volume', 0) or 0) > 0 or (row.get('openInterest', 0) or 0) > 0
        solved_iv = implied_volatility(market_price, current_price, row['strike'], T, r, is_call=is_call) if market_price and market_price > 0 else None

        if solved_iv is not None and is_liquid:
            opt_vol, iv_source = solved_iv, 'solved'
        elif solved_iv is not None:
            # Solvable, but on a zero-volume/zero-OI strike -- the quote may be
            # stale, so the resulting IV can be wildly off (e.g. 200%+). Still
            # shown (traders want to see it), just tagged so the UI can flag it.
            opt_vol, iv_source = solved_iv, 'solved_illiquid'
        elif row.get('impliedVolatility', 0) > 0:
            opt_vol, iv_source = row['impliedVolatility'], 'deribit'
        else:
            opt_vol, iv_source = vol, 'dvol_fallback'

        bs = BlackScholesModel(S=current_price, K=row['strike'], T=T, r=r, sigma=opt_vol)
        if is_call:
            return pd.Series({
                'bs_price': bs.call_price(),
                'delta': bs.call_delta(),
                'gamma': bs.gamma(),
                'theta': bs.call_theta(),
                'vega': bs.vega(),
                'iv_solved': opt_vol,
                'iv_source': iv_source
            })
        else:
            return pd.Series({
                'bs_price': bs.put_price(),
                'delta': bs.put_delta(),
                'gamma': bs.gamma(),
                'theta': bs.put_theta(),
                'vega': bs.vega(),
                'iv_solved': opt_vol,
                'iv_source': iv_source
            })
            
    if not calls.empty:
        greeks = calls.apply(lambda row: calc_greeks(row, True), axis=1)
        calls = pd.concat([calls, greeks], axis=1)
        calls = calls.sort_values(by='strike')
        
    if not puts.empty:
        greeks = puts.apply(lambda row: calc_greeks(row, False), axis=1)
        puts = pd.concat([puts, greeks], axis=1)
        puts = puts.sort_values(by='strike')
        
    return {
        "current_price": current_price,
        "volatility": vol,
        "calls": calls.to_dict(orient="records") if not calls.empty else [],
        "puts": puts.to_dict(orient="records") if not puts.empty else []
    }

@app.get("/api/history")
def get_history(limit: int = 10, db: Session = Depends(get_db)):
    return db.query(SearchHistory).order_by(SearchHistory.timestamp.desc()).limit(limit).all()

@app.post("/api/bookmarks")
def create_bookmark(bookmark: BookmarkCreate, db: Session = Depends(get_db)):
    db_bookmark = Bookmark(**bookmark.dict())
    db.add(db_bookmark)
    db.commit()
    db.refresh(db_bookmark)
    return db_bookmark

@app.get("/api/bookmarks")
def get_bookmarks(db: Session = Depends(get_db)):
    return db.query(Bookmark).order_by(Bookmark.created_at.desc()).all()

class MultiDecayRequest(BaseModel):
    ticker: str
    strikes: List[float]
    expiry: str
    option_type: str = 'call'
    
@app.post("/api/multi-decay")
def get_multi_decay(req: MultiDecayRequest):
    fetcher = DeribitFetcher(req.ticker)
    current_price = fetcher.get_current_price()
    vol = fetcher.get_historical_volatility()
    r = 0.05

    from datetime import datetime
    import numpy as np
    from black_scholes import BlackScholesModel

    exp_date = datetime.strptime(req.expiry, "%Y-%m-%d")
    today = datetime.now()
    total_days = (exp_date - today).days
    if total_days <= 0: total_days = 1

    is_call = req.option_type == 'call'
    calls, puts = fetcher.get_option_chain(req.expiry)
    chain = calls if is_call else puts
    T_now = max(total_days / 365.0, 1e-5)
    smile = build_smile(chain, current_price, T_now, r, is_call=is_call) if not chain.empty else None
    vol_at = smile_interpolator(smile, fallback_vol=vol)

    days_array = np.arange(total_days, -1, -1)

    results = []
    for d in days_array:
        t_years = max(d / 365.0, 1e-5)
        row = {'Days_To_Expiry': int(d)}
        for strike in req.strikes:
            # Each strike decays along its own smile-solved vol, not one flat number
            bs = BlackScholesModel(S=current_price, K=strike, T=t_years, r=r, sigma=vol_at(strike))
            val = bs.call_price() if is_call else bs.put_price()
            row[f"Strike_{strike}"] = val
        results.append(row)

    return results

class MonteCarloRequest(BaseModel):
    ticker: str
    strike: float
    expiry: str
    option_type: str = 'call'
    num_paths: int = 100
    purchase_price: float = 0.0
    investment_amount: float = 5000.0

@app.post("/api/monte-carlo")
def get_monte_carlo(req: MonteCarloRequest):
    fetcher = DeribitFetcher(req.ticker)
    current_price = fetcher.get_current_price()
    vol = fetcher.get_historical_volatility()
    r = 0.05

    from datetime import datetime
    import numpy as np
    from black_scholes import BlackScholesModel

    exp_date = datetime.strptime(req.expiry, "%Y-%m-%d")
    today = datetime.now()
    total_days = (exp_date - today).days
    if total_days <= 0: total_days = 1

    # Underlying paths are simulated under the physical measure using realized/DVOL
    # vol -- that's a real-world drift assumption, distinct from the vol the market
    # implies for this specific contract's price.
    dt = 1.0 / 365.0
    paths = np.zeros((req.num_paths, total_days + 1))
    paths[:, 0] = current_price

    for t in range(1, total_days + 1):
        z = np.random.standard_normal(req.num_paths)
        paths[:, t] = paths[:, t-1] * np.exp((r - 0.5 * vol**2) * dt + vol * np.sqrt(dt) * z)

    # But repricing the option along each path should use the smile-solved vol for
    # THIS strike, since that's what the market is actually paying for the contract.
    is_call = req.option_type == 'call'
    calls, puts = fetcher.get_option_chain(req.expiry)
    chain = calls if is_call else puts
    T_now = max(total_days / 365.0, 1e-5)
    smile = build_smile(chain, current_price, T_now, r, is_call=is_call) if not chain.empty else None
    vol_at = smile_interpolator(smile, fallback_vol=vol)
    contract_sigma = vol_at(req.strike)

    contracts = (req.investment_amount / req.purchase_price) if req.purchase_price > 0 else 0

    traces = []
    for p_idx in range(req.num_paths):
        y_vals = []
        x_vals = []
        for t in range(total_days + 1):
            days_to_exp = total_days - t
            t_years = max(days_to_exp / 365.0, 1e-5)
            sim_price = paths[p_idx, t]
            bs = BlackScholesModel(S=sim_price, K=req.strike, T=t_years, r=r, sigma=contract_sigma)
            val = bs.call_price() if is_call else bs.put_price()
            pnl = (val * contracts) - req.investment_amount
            y_vals.append(pnl)
            x_vals.append(days_to_exp)
        traces.append({
            "x": x_vals,
            "y": y_vals
        })
    return traces

class SurfaceRequest(BaseModel):
    ticker: str
    expiry: str
    option_type: str = 'call'

@app.post("/api/surface")
def get_surface(req: SurfaceRequest):
    fetcher = DeribitFetcher(req.ticker)
    current_price = fetcher.get_current_price()
    vol = fetcher.get_historical_volatility()
    r = 0.05

    from datetime import datetime
    import numpy as np
    from black_scholes import BlackScholesModel

    exp_date = datetime.strptime(req.expiry, "%Y-%m-%d")
    today = datetime.now()
    total_days = (exp_date - today).days
    if total_days <= 0: total_days = 1

    is_call = req.option_type == 'call'
    calls, puts = fetcher.get_option_chain(req.expiry)
    chain = calls if is_call else puts
    T_now = max(total_days / 365.0, 1e-5)
    smile = build_smile(chain, current_price, T_now, r, is_call=is_call) if not chain.empty else None
    vol_at = smile_interpolator(smile, fallback_vol=vol)

    days_array = np.linspace(total_days, 0, 20)
    strikes = np.linspace(current_price * 0.8, current_price * 1.2, 20)

    z_matrix = []

    for d in days_array:
        t_years = max(d / 365.0, 1e-5)
        z_row = []
        for K in strikes:
            # Sticky-strike: each strike keeps the vol solved from today's smile as
            # time passes, since we only observe the smile at one snapshot in time.
            bs = BlackScholesModel(S=current_price, K=K, T=t_years, r=r, sigma=vol_at(K))
            val = bs.call_price() if is_call else bs.put_price()
            z_row.append(val)
        z_matrix.append(z_row)

    return {
        "x": strikes.tolist(),
        "y": days_array.tolist(),
        "z": z_matrix,
        "smile_solved": smile is not None and len(smile) >= 2
    }

class PnlSurfaceRequest(BaseModel):
    ticker: str
    strike: float
    expiry: str
    option_type: str = 'call'
    purchase_price: float = 0.0

@app.post("/api/pnl-surface")
def get_pnl_surface(req: PnlSurfaceRequest):
    """
    3D surface: X = Underlying Price, Y = Days to Expiry, Z = P&L
    Shows how profit changes as the underlying moves AND time passes.
    """
    fetcher = DeribitFetcher(req.ticker)
    current_price = fetcher.get_current_price()
    vol = fetcher.get_historical_volatility()
    r = 0.05

    from datetime import datetime
    import numpy as np
    from black_scholes import BlackScholesModel

    exp_date = datetime.strptime(req.expiry, "%Y-%m-%d")
    today = datetime.now()
    total_days = (exp_date - today).days
    if total_days <= 0: total_days = 1

    is_call = req.option_type == 'call'
    calls, puts = fetcher.get_option_chain(req.expiry)
    chain = calls if is_call else puts
    T_now = max(total_days / 365.0, 1e-5)
    smile = build_smile(chain, current_price, T_now, r, is_call=is_call) if not chain.empty else None
    sigma = smile_interpolator(smile, fallback_vol=vol)(req.strike)

    # X axis: range of underlying prices from -30% to +30% of current
    underlying_prices = np.linspace(current_price * 0.7, current_price * 1.3, 25)
    # Y axis: days to expiry
    days_array = np.linspace(total_days, 0, 20)

    entry_price = req.purchase_price if req.purchase_price > 0 else None
    # If no purchase price given, compute it from current BS value
    if entry_price is None:
        bs_now = BlackScholesModel(S=current_price, K=req.strike, T=T_now, r=r, sigma=sigma)
        entry_price = bs_now.call_price() if is_call else bs_now.put_price()

    z_matrix = []
    for d in days_array:
        t_years = max(d / 365.0, 1e-5)
        z_row = []
        for S in underlying_prices:
            bs = BlackScholesModel(S=S, K=req.strike, T=t_years, r=r, sigma=sigma)
            val = bs.call_price() if is_call else bs.put_price()
            pnl = val - entry_price
            z_row.append(pnl)
        z_matrix.append(z_row)

    return {
        "x": underlying_prices.tolist(),
        "y": days_array.tolist(),
        "z": z_matrix,
        "strike": req.strike,
        "current_price": current_price,
        "entry_price": entry_price,
        "implied_vol": sigma
    }

class MultiPnlSurfaceRequest(BaseModel):
    ticker: str
    strikes: List[float]
    expiry: str
    option_type: str = 'call'
    purchase_prices: List[float] = []

@app.post("/api/multi-pnl-surface")
def get_multi_pnl_surface(req: MultiPnlSurfaceRequest):
    """
    Multiple overlaid P&L surfaces on the same X/Y grid.
    Each strike gets its own Z matrix.
    """
    fetcher = DeribitFetcher(req.ticker)
    current_price = fetcher.get_current_price()
    vol = fetcher.get_historical_volatility()
    r = 0.05

    from datetime import datetime
    import numpy as np
    from black_scholes import BlackScholesModel

    exp_date = datetime.strptime(req.expiry, "%Y-%m-%d")
    today = datetime.now()
    total_days = (exp_date - today).days
    if total_days <= 0: total_days = 1

    is_call = req.option_type == 'call'
    calls, puts = fetcher.get_option_chain(req.expiry)
    chain = calls if is_call else puts
    t_now = max(total_days / 365.0, 1e-5)
    smile = build_smile(chain, current_price, t_now, r, is_call=is_call) if not chain.empty else None
    vol_at = smile_interpolator(smile, fallback_vol=vol)

    underlying_prices = np.linspace(current_price * 0.7, current_price * 1.3, 25)
    days_array = np.linspace(total_days, 0, 20)

    surfaces = []
    for i, strike in enumerate(req.strikes[:5]):
        # Each strike reprices along its own smile-solved vol, not one flat number
        sigma = vol_at(strike)

        # Get entry price
        if i < len(req.purchase_prices) and req.purchase_prices[i] > 0:
            entry_price = req.purchase_prices[i]
        else:
            bs_now = BlackScholesModel(S=current_price, K=strike, T=t_now, r=r, sigma=sigma)
            entry_price = bs_now.call_price() if is_call else bs_now.put_price()

        z_matrix = []
        for d in days_array:
            t_years = max(d / 365.0, 1e-5)
            z_row = []
            for S in underlying_prices:
                bs = BlackScholesModel(S=S, K=strike, T=t_years, r=r, sigma=sigma)
                val = bs.call_price() if is_call else bs.put_price()
                pnl = val - entry_price
                z_row.append(pnl)
            z_matrix.append(z_row)

        surfaces.append({
            "z": z_matrix,
            "strike": strike,
            "entry_price": entry_price,
            "implied_vol": sigma
        })

    return {
        "x": underlying_prices.tolist(),
        "y": days_array.tolist(),
        "surfaces": surfaces,
        "current_price": current_price
    }

# Default staking/lending APRs
STAKING_RATES = {"BTC": 0.03, "ETH": 0.035, "SOL": 0.065}

class DominanceRequest(BaseModel):
    ticker: str
    strike: float
    expiry: str
    option_type: str = 'call'
    purchase_price: float = 0.0
    staking_apr: float = 0.0  # If 0, use default for ticker
    investment_amount: float = 10000.0

@app.post("/api/dominance-surface")
def get_dominance_surface(req: DominanceRequest):
    """
    Computes three Z-matrices on the same (Underlying Price x Time) grid:
      1. Options P&L surface
      2. Spot + Staking rewards surface
      3. Dominance = Options - Spot (positive = options win)
    """
    fetcher = DeribitFetcher(req.ticker)
    current_price = fetcher.get_current_price()
    vol = fetcher.get_historical_volatility()
    r = 0.05

    from datetime import datetime
    import numpy as np
    from black_scholes import BlackScholesModel

    exp_date = datetime.strptime(req.expiry, "%Y-%m-%d")
    today = datetime.now()
    total_days = (exp_date - today).days
    if total_days <= 0: total_days = 1

    is_call = req.option_type == 'call'
    calls, puts = fetcher.get_option_chain(req.expiry)
    chain = calls if is_call else puts
    t_now = max(total_days / 365.0, 1e-5)
    smile = build_smile(chain, current_price, t_now, r, is_call=is_call) if not chain.empty else None
    sigma = smile_interpolator(smile, fallback_vol=vol)(req.strike)

    staking_apr = req.staking_apr if req.staking_apr > 0 else STAKING_RATES.get(req.ticker, 0.03)

    underlying_prices = np.linspace(current_price * 0.7, current_price * 1.3, 30)
    days_array = np.linspace(total_days, 0, 25)

    # Entry price for the option
    entry_price = req.purchase_price
    if entry_price <= 0:
        bs_now = BlackScholesModel(S=current_price, K=req.strike, T=t_now, r=r, sigma=sigma)
        entry_price = bs_now.call_price() if is_call else bs_now.put_price()
    
    # How many option contracts can we buy with the investment
    contracts = req.investment_amount / entry_price if entry_price > 0 else 0
    # How many coins can we buy spot
    coins_spot = req.investment_amount / current_price if current_price > 0 else 0
    
    z_options = []
    z_spot_staking = []
    z_dominance = []
    
    for d in days_array:
        t_years = max(d / 365.0, 1e-5)
        days_elapsed = total_days - d  # how many days have passed
        
        row_opt = []
        row_spot = []
        row_dom = []
        
        for S in underlying_prices:
            # ── Options P&L ──
            bs = BlackScholesModel(S=S, K=req.strike, T=t_years, r=r, sigma=sigma)
            opt_val = bs.call_price() if is_call else bs.put_price()
            option_pnl = (opt_val * contracts) - req.investment_amount
            
            # ── Spot + Staking P&L ──
            # Spot P&L: coins * (current_price_at_S - entry_price)
            spot_pnl = coins_spot * (S - current_price)
            
            # Staking rewards: compound daily
            # After days_elapsed days at staking_apr:
            # reward = principal * ((1 + apr/365)^days_elapsed - 1)
            staking_reward = req.investment_amount * ((1 + staking_apr / 365.0) ** days_elapsed - 1)
            
            total_spot = spot_pnl + staking_reward
            
            # ── Dominance ──
            dominance = option_pnl - total_spot
            
            row_opt.append(option_pnl)
            row_spot.append(total_spot)
            row_dom.append(dominance)
        
        z_options.append(row_opt)
        z_spot_staking.append(row_spot)
        z_dominance.append(row_dom)
    
    return {
        "x": underlying_prices.tolist(),
        "y": days_array.tolist(),
        "z_options": z_options,
        "z_spot_staking": z_spot_staking,
        "z_dominance": z_dominance,
        "current_price": current_price,
        "strike": req.strike,
        "entry_price": entry_price,
        "staking_apr": staking_apr,
        "investment": req.investment_amount,
        "implied_vol": sigma
    }

class SmileRequest(BaseModel):
    ticker: str
    expiry: str
    option_type: str = 'call'

@app.post("/api/smile")
def get_smile(req: SmileRequest):
    """
    The volatility smile: for every strike in the live chain, invert the market's
    quoted price through Black-Scholes via Newton-Raphson/Brent to recover the vol
    the market is actually implying for that specific contract -- as opposed to the
    single flat DVOL index number used elsewhere as a fallback.
    """
    fetcher = DeribitFetcher(req.ticker)
    current_price = fetcher.get_current_price()
    r = 0.05

    from datetime import datetime
    exp_date = datetime.strptime(req.expiry, "%Y-%m-%d")
    today = datetime.now()
    total_days = (exp_date - today).days
    if total_days <= 0: total_days = 1
    T = total_days / 365.0

    is_call = req.option_type == 'call'
    calls, puts = fetcher.get_option_chain(req.expiry)
    chain = calls if is_call else puts

    if chain.empty:
        return {"strikes": [], "implied_vols": [], "market_prices": [], "current_price": current_price}

    smile = build_smile(chain, current_price, T, r, is_call=is_call)

    return {
        "strikes": smile['strike'].tolist(),
        "implied_vols": smile['implied_vol'].tolist(),
        "market_prices": smile['market_price'].tolist(),
        "current_price": current_price
    }

