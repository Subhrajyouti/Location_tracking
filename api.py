from flask import Flask, jsonify, request
from locationsharinglib import Service
from haversine import haversine, Unit
import requests
import datetime

app = Flask(__name__)

# --- CONFIGURATION ---
COOKIES_FILE = 'cookies.txt'
GOOGLE_EMAIL = 'mahantasubhra243@gmail.com'

# Initialize the service once at startup
try:
    service = Service(cookies_file=COOKIES_FILE, authenticating_account=GOOGLE_EMAIL)
except Exception as e:
    print(f"Failed to initialize Google Service: {e}")
    service = None

def get_road_data(loc_a, loc_b):
    """Fetches driving distance and time from OSRM API"""
    url = f"http://router.project-osrm.org/route/v1/driving/{loc_a[1]},{loc_a[0]};{loc_b[1]},{loc_b[0]}?overview=false"
    try:
        response = requests.get(url, timeout=5)
        data = response.json()
        if data['code'] == 'Ok':
            return data['routes'][0]['distance'], data['routes'][0]['duration']
    except:
        pass
    return None, None

@app.route('/get_distance', methods=['GET'])
def get_distance():
    # Get names from URL parameters, e.g., /get_distance?p1=khushi&p2=pompi
    p1_name = request.args.get('p1')
    p2_name = request.args.get('p2')

    if not p1_name or not p2_name:
        return jsonify({"error": "Please provide p1 and p2 parameters"}), 400

    try:
        person_a = service.get_person_by_nickname(p1_name)
        person_b = service.get_person_by_nickname(p2_name)

        if not person_a or not person_b:
            return jsonify({"error": "One or both persons not found"}), 404

        loc_a = (person_a.latitude, person_a.longitude)
        loc_b = (person_b.latitude, person_b.longitude)

        # Calculations
        air_dist = haversine(loc_a, loc_b, unit=Unit.KILOMETERS)
        road_dist_m, time_sec = get_road_data(loc_a, loc_b)

        # Construct Response
        response = {
            "status": "success",
            "timestamp": datetime.datetime.now().isoformat(),
            "people": {
                p1_name: {
                    "lat": person_a.latitude,
                    "lon": person_a.longitude,
                    "address": person_a.address, # Current place name from Google
                    "battery": person_a.battery_level
                },
                p2_name: {
                    "lat": person_b.latitude,
                    "lon": person_b.longitude,
                    "address": person_b.address,
                    "battery": person_b.battery_level
                }
            },
            "metrics": {
                "straight_line_km": round(air_dist, 3),
                "road_distance_km": round(road_dist_m / 1000, 2) if road_dist_m else None,
                "estimated_time": str(datetime.timedelta(seconds=int(time_sec))) if time_sec else None,
                "time_seconds": time_sec
            }
        }
        return jsonify(response)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Run the server
    app.run(host='0.0.0.0', port=5000, debug=True)