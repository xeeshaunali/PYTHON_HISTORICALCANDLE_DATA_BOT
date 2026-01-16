from flask import Flask, request, jsonify
from flask_cors import CORS
import ccxt
import pandas as pd
import time
from datetime import datetime, timedelta

app = Flask(__name__)
CORS(app)  # Allow cross-origin requests from the frontend

@app.route('/fetch_data', methods=['POST'])
def fetch_data():
    try:
        data = request.get_json()
        symbol = data.get('symbol', 'BTC/USDT')
        timeframe = data.get('timeframe', '4h')
        years = int(data.get('years', 5))

        # Initialize Binance exchange
        exchange = ccxt.binance()

        # Calculate start and end timestamps
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=years * 365)
        end_timestamp = int(end_time.timestamp() * 1000)
        start_timestamp = int(start_time.timestamp() * 1000)

        # Function to fetch OHLCV data
        def fetch_ohlcv(symbol, timeframe, start_timestamp, end_timestamp):
            all_data = []
            while start_timestamp < end_timestamp:
                try:
                    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, since=start_timestamp, limit=1000)
                    if not ohlcv:
                        break
                    all_data.extend(ohlcv)
                    start_timestamp = ohlcv[-1][0] + 1
                    time.sleep(0.1)
                except Exception as e:
                    return {'error': f"Error fetching data: {str(e)}"}
            return all_data

        # Fetch data
        ohlcv_data = fetch_ohlcv(symbol, timeframe, start_timestamp, end_timestamp)
        if isinstance(ohlcv_data, dict) and 'error' in ohlcv_data:
            return jsonify(ohlcv_data), 500

        # Convert to DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
        df['Time (UTC)'] = pd.to_datetime(df['Timestamp'], unit='ms')
        df = df[['Time (UTC)', 'Open', 'High', 'Low', 'Close', 'Volume']]

        # Convert DataFrame to JSON
        data = df.to_dict(orient='records')
        return jsonify({
            'data': data,
            'message': f"Fetched {len(data)} rows of data for {symbol} ({timeframe})"
        })

    except Exception as e:
        return jsonify({'error': f"Server error: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)