import requests
import pandas as pd
from datetime import datetime
import numpy as np

class DeribitFetcher:
    def __init__(self, currency="BTC"):
        """
        Initialize the Deribit data fetcher.
        Currency should be 'BTC', 'ETH', or 'SOL'.
        """
        self.currency = currency.upper()
        self.base_url = "https://deribit.com/api/v2/public/"
        
    def get_current_price(self):
        """Fetch the current underlying index price for the currency."""
        url = f"{self.base_url}get_index_price?index_name={self.currency.lower()}_usd"
        response = requests.get(url)
        data = response.json()
        if 'result' in data:
            return data['result']['index_price']
        raise ValueError(f"Could not fetch index price for {self.currency}")

    def get_historical_volatility(self):
        """
        Fetch the current implied volatility index (DVOL) for the currency.
        This serves as a better forward-looking volatility measure than historical.
        """
        url = f"{self.base_url}get_volatility_index_data?currency={self.currency}&resolution=1D&start_timestamp={int(datetime.now().timestamp()-86400)*1000}&end_timestamp={int(datetime.now().timestamp())*1000}"
        response = requests.get(url)
        data = response.json()
        if 'result' in data and len(data['result']['data']) > 0:
            # DVOL is usually represented as a whole number (e.g. 65.5 for 65.5%)
            dvol = data['result']['data'][-1][4] # Using closing DVOL
            return dvol / 100.0
        
        # Fallback to standard 60% IV if fetch fails
        return 0.60
        
    def get_expirations(self):
        """Fetch all available expiration dates for the currency options."""
        url = f"{self.base_url}get_instruments?currency={self.currency}&kind=option&expired=false"
        response = requests.get(url)
        data = response.json()
        if 'result' not in data:
            return []
            
        instruments = data['result']
        # Instrument names format: BTC-27MAY22-30000-C
        expirations = set()
        for inst in instruments:
            parts = inst['instrument_name'].split('-')
            if len(parts) >= 2:
                exp_str = parts[1] # e.g., 27MAY22
                # Convert 27MAY22 to YYYY-MM-DD
                try:
                    exp_date = datetime.strptime(exp_str, "%d%b%y").strftime("%Y-%m-%d")
                    expirations.add(exp_date)
                except ValueError:
                    pass
        return sorted(list(expirations))
        
    def get_option_chain(self, target_expiration_date):
        """
        Fetch the option chain summary for a specific expiration date.
        target_expiration_date should be 'YYYY-MM-DD'.
        """
        url = f"{self.base_url}get_book_summary_by_currency?currency={self.currency}&kind=option"
        response = requests.get(url)
        data = response.json()
        
        if 'result' not in data:
            return pd.DataFrame(), pd.DataFrame()
            
        summaries = data['result']
        
        # Convert target date to Deribit format DDMMMYY (e.g., 27MAY22)
        target_dt = datetime.strptime(target_expiration_date, "%Y-%m-%d")
        target_deribit_format = target_dt.strftime("%d%b%y").upper()
        
        calls = []
        puts = []
        
        for summary in summaries:
            inst_name = summary['instrument_name']
            parts = inst_name.split('-')
            if len(parts) == 4:
                currency, exp_str, strike_str, opt_type = parts
                
                if exp_str == target_deribit_format:
                    strike = float(strike_str)
                    
                    # Deribit option prices are quoted in the underlying cryptocurrency.
                    # We need to multiply the 'ask_price' by the underlying price to get USD value.
                    underlying_price = summary.get('estimated_delivery_price', summary.get('underlying_price', 0))
                    if underlying_price == 0:
                        continue
                        
                    def safe_get(key, fallback=0):
                        val = summary.get(key)
                        return float(val) if val is not None else fallback
                        
                    ask_crypto = safe_get('ask_price')
                    if ask_crypto == 0:
                        ask_crypto = safe_get('mark_price')
                        
                    bid_crypto = safe_get('bid_price')
                    last_crypto = safe_get('last')
                    if last_crypto == 0:
                        last_crypto = safe_get('mark_price')
                        
                    ask_usd = ask_crypto * underlying_price
                    
                    row = {
                        'strike': strike,
                        'ask': ask_usd,
                        'bid': bid_crypto * underlying_price,
                        'lastPrice': last_crypto * underlying_price,
                        'volume': safe_get('volume'),
                        'openInterest': safe_get('open_interest'),
                        'impliedVolatility': safe_get('ask_iv', safe_get('mark_iv')) / 100.0
                    }
                    
                    if opt_type == 'C':
                        calls.append(row)
                    elif opt_type == 'P':
                        puts.append(row)
                        
        calls_df = pd.DataFrame(calls)
        puts_df = pd.DataFrame(puts)
        
        return calls_df, puts_df
