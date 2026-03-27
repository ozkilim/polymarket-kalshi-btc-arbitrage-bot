import requests
import datetime
import pytz
import re
from get_current_markets import get_current_market_urls

# Configuration
KALSHI_API_URL = "https://api.elections.kalshi.com/trade-api/v2/markets"

def get_btc_current_price():
    """Get current BTC price using Kraken."""
    try:
        response = requests.get("https://api.kraken.com/0/public/Ticker",
                                params={"pair": "XBTUSD"}, timeout=5)
        response.raise_for_status()
        data = response.json()
        price = float(data["result"]["XXBTZUSD"]["c"][0])
        return price, None
    except Exception as e:
        return None, str(e)

def get_kalshi_markets(event_ticker):
    try:
        params = {"limit": 100, "event_ticker": event_ticker}
        response = requests.get(KALSHI_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        return data.get('markets', []), None
    except Exception as e:
        return None, str(e)

def parse_strike(subtitle):
    # Format: "$96,250 or above"
    # Extract number, remove commas
    match = re.search(r'\$([\d,]+)', subtitle)
    if match:
        return float(match.group(1).replace(',', ''))
    return 0.0

def fetch_kalshi_data_struct():
    """
    Fetches current Kalshi markets and returns a list of market dictionaries.
    """
    try:
        # Get current market info
        market_info = get_current_market_urls()
        kalshi_url = market_info["kalshi"]
        
        # Extract event ticker from URL
        event_ticker = kalshi_url.split("/")[-1].upper()
        
        # Fetch Current BTC Price
        current_price, err = get_btc_current_price()
        
        # Fetch Kalshi Markets
        markets, err = get_kalshi_markets(event_ticker)
        if err:
            return None, f"Kalshi Error: {err}"
            
        if not markets:
            return [], None
            
        # Parse strikes and sort
        market_data = []
        for m in markets:
            strike = parse_strike(m.get('yes_sub_title', '') or m.get('subtitle', ''))
            if strike > 0:
                # New Kalshi API returns dollar strings; convert to cents (int) for compatibility
                yes_ask = round(float(m.get('yes_ask_dollars', 0)) * 100)
                yes_bid = round(float(m.get('yes_bid_dollars', 0)) * 100)
                no_ask = round(float(m.get('no_ask_dollars', 0)) * 100)
                no_bid = round(float(m.get('no_bid_dollars', 0)) * 100)
                market_data.append({
                    'strike': strike,
                    'yes_bid': yes_bid,
                    'yes_ask': yes_ask,
                    'no_bid': no_bid,
                    'no_ask': no_ask,
                    'subtitle': m.get('yes_sub_title', '') or m.get('subtitle', '')
                })
                
        # Sort by strike price
        market_data.sort(key=lambda x: x['strike'])
        
        return {
            "event_ticker": event_ticker,
            "current_price": current_price,
            "markets": market_data
        }, None
        
    except Exception as e:
        return None, str(e)

def main():
    data, err = fetch_kalshi_data_struct()
    
    if err:
        print(f"Error: {err}")
        return
        
    print(f"Fetching data for Event: {data['event_ticker']}")
    if data['current_price']:
        print(f"CURRENT PRICE: ${data['current_price']:,.2f}")
    
    market_data = data['markets']
    if not market_data:
        print("No markets found.")
        return

    # Find the market closest to current price for display
    current_price = data['current_price'] or 0
    closest_idx = 0
    min_diff = float('inf')
    
    for i, m in enumerate(market_data):
        diff = abs(m['strike'] - current_price)
        if diff < min_diff:
            min_diff = diff
            closest_idx = i
            
    # Select 3 markets
    start_idx = max(0, closest_idx - 1)
    end_idx = min(len(market_data), start_idx + 3)
    
    if end_idx - start_idx < 3 and start_idx > 0:
        start_idx = max(0, end_idx - 3)
        
    selected_markets = market_data[start_idx:end_idx]
    
    # Print Data
    print("-" * 30)
    for i, m in enumerate(selected_markets):
        print(f"PRICE TO BEAT {i+1}: {m['subtitle']}")
        print(f"BUY YES PRICE {i+1}: {m['yes_ask']}c, BUY NO PRICE {i+1}: {m['no_ask']}c")
        print()

if __name__ == "__main__":
    main()
