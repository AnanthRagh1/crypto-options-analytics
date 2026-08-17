import argparse
import sys
import plotly.express as px
from data_fetcher import OptionDataFetcher
from trajectory import TrajectoryGenerator

def main():
    parser = argparse.ArgumentParser(description="Options Payoff Trajectory Graph Generator")
    parser.add_argument("--ticker", type=str, required=True, help="Stock ticker (e.g. AAPL)")
    parser.add_argument("--strike", type=float, required=True, help="Strike price of the option")
    parser.add_argument("--expiry", type=str, required=True, help="Expiration date (YYYY-MM-DD)")
    parser.add_argument("--investment", type=float, required=True, help="Amount to invest")
    parser.add_argument("--type", type=str, choices=['call', 'put'], default='call', help="Option type")
    
    args = parser.parse_args()
    
    print(f"Fetching data for {args.ticker}...")
    try:
        fetcher = OptionDataFetcher(args.ticker)
        current_price = fetcher.get_current_price()
        volatility = fetcher.get_historical_volatility()
        r = fetcher.get_risk_free_rate()
        
        print("Fetching option chain...")
        calls, puts = fetcher.get_option_chain(args.expiry)
        
        chain = calls if args.type.lower() == 'call' else puts
        
        # Find the specific strike
        option_row = chain[chain['strike'] == args.strike]
        
        if option_row.empty:
            print(f"Strike {args.strike} not found for expiry {args.expiry}")
            sys.exit(1)
            
        ask_price = option_row['ask'].iloc[0]
        if pd.isna(ask_price) or ask_price <= 0:
            ask_price = option_row['lastPrice'].iloc[0]
            
        print(f"Found option. Current Ask/Last Price: {ask_price}")
        
        generator = TrajectoryGenerator(
            current_price=current_price,
            strike=args.strike,
            purchase_price=ask_price,
            investment_amount=args.investment,
            expiration_date=args.expiry,
            r=r,
            sigma=volatility,
            is_call=(args.type.lower() == 'call')
        )
        
        print("Generating trajectory data...")
        # Custom scenarios: Crash (-20%), Dip (-10%), Current, Target (+10%), Moon (+20%)
        scenarios = [
            current_price * 0.8,
            current_price * 0.9,
            current_price,
            current_price * 1.1,
            current_price * 1.2
        ]
        
        df = generator.generate_data(price_scenarios=scenarios)
        
        print("Creating interactive plot...")
        fig = px.line(
            df, 
            x="Days_To_Expiry", 
            y="Settlement_Amount", 
            color="Price_Scenario",
            title=f"Payoff Trajectory for {args.ticker} ${args.strike} {args.type.upper()} Expiring {args.expiry}",
            labels={
                "Days_To_Expiry": "Days Remaining to Expiry",
                "Settlement_Amount": "Net Cash Settlement ($)",
                "Price_Scenario": "Underlying Price Scenario"
            },
            markers=True
        )
        
        # Invert X axis so time flows left to right (from max days to 0 days)
        fig.update_layout(xaxis=dict(autorange="reversed"))
        
        # Add a horizontal line at 0 for breakeven
        fig.add_hline(y=0, line_dash="dash", line_color="red", annotation_text="Breakeven")
        
        output_file = "trajectory_graph.html"
        fig.write_html(output_file)
        print(f"\nSuccess! Open '{output_file}' in your web browser to view the interactive graph.")
        
    except Exception as e:
        print(f"Error generating graph: {e}")

if __name__ == "__main__":
    import pandas as pd
    main()
