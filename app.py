import argparse
import sys
from data_fetcher import OptionDataFetcher
from screener import OptionScreener

def main():
    parser = argparse.ArgumentParser(description="Options Strategy ROI Analyzer")
    parser.add_argument("--ticker", type=str, required=True, help="Stock ticker (e.g. AAPL, NVDA, RELIANCE.NS)")
    parser.add_argument("--target_price", type=float, required=True, help="Your target price for the underlying asset")
    parser.add_argument("--investment", type=float, required=True, help="Amount to invest in dollars/rupees")
    parser.add_argument("--target_days", type=int, default=None, help="Days from now when target price is hit. Default is at expiry.")
    
    args = parser.parse_args()

    print(f"\n--- Analyzing Options for {args.ticker} ---")
    
    try:
        fetcher = OptionDataFetcher(args.ticker)
        current_price = fetcher.get_current_price()
        print(f"Current Price: {current_price:.2f}")
        
        volatility = fetcher.get_historical_volatility()
        print(f"Historical Volatility: {volatility*100:.2f}%")
        
        r = fetcher.get_risk_free_rate()
        print(f"Risk-Free Rate: {r*100:.2f}%")
        
        expirations = fetcher.get_expirations()
        if not expirations:
            print("No options data available for this ticker.")
            sys.exit(1)
            
        print(f"Found {len(expirations)} expiration dates.")
        
        # Take the next 4 expirations for analysis to save time/requests
        expirations_to_analyze = expirations[:4]
        
        screener = OptionScreener(
            current_price=current_price,
            target_price=args.target_price,
            investment_amount=args.investment,
            risk_free_rate=r,
            volatility=volatility
        )
        
        all_results = []
        
        for exp in expirations_to_analyze:
            print(f"Fetching option chain for {exp}...")
            calls, _ = fetcher.get_option_chain(exp)
            
            # Filter somewhat liquid options (volume > 0 or open interest > 0)
            calls = calls[(calls['volume'] > 0) | (calls['openInterest'] > 0)]
            
            # Filter strikes within a reasonable range (e.g. +/- 30% of current price)
            calls = calls[(calls['strike'] >= current_price * 0.7) & (calls['strike'] <= current_price * 1.3)]
            
            res = screener.evaluate_calls(calls, exp, target_days_from_now=args.target_days)
            all_results.append(res)
            
        import pandas as pd
        if all_results:
            final_df = pd.concat(all_results, ignore_index=True)
            # Sort by highest ROI
            final_df = final_df.sort_values(by='projected_roi_pct', ascending=False)
            
            # Filter out invalid entries
            final_df = final_df[final_df['projected_roi_pct'] > 0]
            
            if final_df.empty:
                print("\nNo profitable options found matching the criteria.")
            else:
                print("\n=== Top 10 Options to Buy (Ranked by Projected ROI) ===")
                # Select top 10
                top_10 = final_df.head(10).copy()
                
                # Format columns for display
                top_10['strike'] = top_10['strike'].apply(lambda x: f"{x:.2f}")
                top_10['current_ask'] = top_10['current_ask'].apply(lambda x: f"{x:.2f}")
                top_10['invested_amount'] = top_10['invested_amount'].apply(lambda x: f"{x:.2f}")
                top_10['projected_profit'] = top_10['projected_profit'].apply(lambda x: f"{x:.2f}")
                top_10['projected_roi_pct'] = top_10['projected_roi_pct'].apply(lambda x: f"{x:.2f}%")
                
                cols_to_display = ['expiration', 'strike', 'current_ask', 'contracts_bought', 'invested_amount', 'projected_profit', 'projected_roi_pct']
                print(top_10[cols_to_display].to_string(index=False))
                
                print(f"\n* Note: ROI assumes underlying hits {args.target_price} by target date/expiry.")
        else:
            print("No results calculated.")

    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()
