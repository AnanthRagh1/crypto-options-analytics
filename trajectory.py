import pandas as pd
import numpy as np
from datetime import datetime
from black_scholes import BlackScholesModel

class TrajectoryGenerator:
    def __init__(self, current_price, strike, purchase_price, investment_amount, expiration_date, r, sigma, is_call=True):
        self.S0 = current_price
        self.K = strike
        self.purchase_price = purchase_price
        self.investment = investment_amount
        self.expiration_date = expiration_date
        self.r = r
        self.sigma = sigma
        self.is_call = is_call
        
        # Crypto options do not use the *100 equity multiplier (1 contract = 1 Coin typically, and fractional is allowed)
        self.contract_cost = self.purchase_price
        self.num_contracts = (self.investment / self.contract_cost) if self.contract_cost > 0 else 0
        self.actual_invested = self.num_contracts * self.contract_cost

    def generate_data(self, price_scenarios=None):
        """
        Generate trajectory data mapping Days to Expiry (X) vs Settlement Amount (Y)
        for various price scenarios.
        """
        if price_scenarios is None:
            # Default scenarios: Current, -10%, -5%, +5%, +10%, +20%
            price_scenarios = [
                self.S0 * 0.9,
                self.S0 * 0.95,
                self.S0,
                self.S0 * 1.05,
                self.S0 * 1.1,
                self.S0 * 1.2
            ]
            
        exp_date = datetime.strptime(self.expiration_date, "%Y-%m-%d")
        today = datetime.now()
        total_days = (exp_date - today).days
        
        if total_days <= 0:
            total_days = 1
            
        # We want to plot from total_days down to 0
        days_array = np.arange(total_days, -1, -1)
        
        data = []
        
        for scenario_price in price_scenarios:
            for d in days_array:
                t_years = max(d / 365.0, 1e-5)
                
                bs = BlackScholesModel(
                    S=scenario_price,
                    K=self.K,
                    T=t_years,
                    r=self.r,
                    sigma=self.sigma
                )
                
                option_value = bs.call_price() if self.is_call else bs.put_price()
                
                # Total value of position (no *100 for crypto)
                position_value = option_value * self.num_contracts
                net_settlement = position_value - self.actual_invested
                
                data.append({
                    'Days_To_Expiry': d,
                    'Price_Scenario': f"${scenario_price:.2f}",
                    'Settlement_Amount': net_settlement,
                    'Option_Value': option_value
                })
                
        return pd.DataFrame(data)
