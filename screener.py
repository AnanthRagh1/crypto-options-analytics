import pandas as pd
from datetime import datetime
from black_scholes import BlackScholesModel

class OptionScreener:
    def __init__(self, current_price, target_price, investment_amount, risk_free_rate, volatility):
        self.S0 = current_price
        self.target_price = target_price
        self.investment = investment_amount
        self.r = risk_free_rate
        self.sigma = volatility

    def calculate_days_to_expiry(self, expiration_date):
        """Calculate time to expiry in years."""
        exp_date = datetime.strptime(expiration_date, "%Y-%m-%d")
        today = datetime.now()
        days_to_expiry = (exp_date - today).days
        # If it's today, we set a tiny fraction
        if days_to_expiry <= 0:
            return 1e-5
        return days_to_expiry / 365.0

    def evaluate_calls(self, calls_df, expiration_date, target_days_from_now=None):
        """
        Evaluate Call options for ROI.
        We assume the user expects the stock to reach 'target_price' by 'target_days_from_now'.
        If target_days_from_now is None, we assume it hits the target at expiry.
        """
        results = []
        T_expiry = self.calculate_days_to_expiry(expiration_date)
        
        if target_days_from_now is not None:
            T_target = (T_expiry * 365.0 - target_days_from_now) / 365.0
            if T_target < 0:
                T_target = 1e-5
        else:
            T_target = 1e-5 # Evaluate payoff at expiry
        
        for index, row in calls_df.iterrows():
            strike = row['strike']
            ask_price = row['ask']
            bid_price = row['bid']
            
            # Use mid price or ask price. To be conservative, use ask price as purchase price.
            # If ask is 0 or NaN, try to use lastPrice
            purchase_price = ask_price
            if pd.isna(purchase_price) or purchase_price <= 0:
                purchase_price = row['lastPrice']
                
            if pd.isna(purchase_price) or purchase_price <= 0:
                continue # Skip invalid data
                
            # Usually option contracts are a multiplier of 100 shares
            contract_cost = purchase_price * 100
            
            # How many contracts can we buy?
            if contract_cost > self.investment:
                continue # Cannot afford even 1 contract
                
            num_contracts = int(self.investment // contract_cost)
            actual_invested = num_contracts * contract_cost
            
            # Use Black-Scholes to estimate the price of this option when stock hits target_price
            bs = BlackScholesModel(
                S=self.target_price,
                K=strike,
                T=T_target,
                r=self.r,
                sigma=self.sigma
            )
            
            future_price = bs.call_price()
            future_contract_value = future_price * 100
            total_future_value = num_contracts * future_contract_value
            
            net_profit = total_future_value - actual_invested
            roi = (net_profit / actual_invested) * 100 if actual_invested > 0 else 0
            
            results.append({
                'strike': strike,
                'type': 'Call',
                'expiration': expiration_date,
                'current_ask': purchase_price,
                'implied_vol': row['impliedVolatility'],
                'contracts_bought': num_contracts,
                'invested_amount': actual_invested,
                'projected_price_at_target': future_price,
                'projected_profit': net_profit,
                'projected_roi_pct': roi
            })
            
        return pd.DataFrame(results).sort_values(by='projected_roi_pct', ascending=False)
