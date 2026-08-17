import yfinance as yf
import pandas as pd
from datetime import datetime
import numpy as np

class OptionDataFetcher:
    def __init__(self, ticker_symbol):
        """
        Initialize fetcher for a specific ticker.
        For US markets, use tickers like 'AAPL', 'NVDA'.
        For Indian markets via Yahoo Finance, use tickers like 'RELIANCE.NS', 'TCS.NS'.
        """
        self.ticker_symbol = ticker_symbol
        self.ticker = yf.Ticker(ticker_symbol)
        
    def get_current_price(self):
        """Get the latest closing price of the underlying asset."""
        hist = self.ticker.history(period="1d")
        if hist.empty:
            raise ValueError(f"Could not fetch current price for {self.ticker_symbol}")
        return hist['Close'].iloc[-1]
        
    def get_historical_volatility(self, days=30):
        """Estimate historical volatility based on daily returns."""
        hist = self.ticker.history(period=f"{days}d")
        if hist.empty or len(hist) < 2:
            return 0.20 # Default to 20% if not enough data
        
        hist['Returns'] = np.log(hist['Close'] / hist['Close'].shift(1))
        # Annualize the volatility (252 trading days in a year)
        volatility = hist['Returns'].std() * np.sqrt(252)
        return volatility

    def get_expirations(self):
        """Get a list of available expiration dates."""
        return self.ticker.options
        
    def get_option_chain(self, expiration_date):
        """
        Fetch the option chain for a specific expiration date.
        Returns a tuple of DataFrames: (calls, puts)
        """
        opts = self.ticker.option_chain(expiration_date)
        return opts.calls, opts.puts
        
    def get_risk_free_rate(self):
        """
        Fetch the current risk-free rate. 
        As a simple proxy, we can use the 10-year US Treasury yield (^TNX).
        For Indian markets, we could use Indian 10-year bond yield but that's harder to get stably via yfinance.
        We'll use a constant 0.05 (5%) for simplicity if fetch fails.
        """
        try:
            tnx = yf.Ticker("^TNX")
            rate = tnx.history(period="1d")['Close'].iloc[-1] / 100.0
            return rate
        except Exception:
            return 0.05 # Default 5%
