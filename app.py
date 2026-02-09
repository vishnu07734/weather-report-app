from flask import Flask, render_template, request
import requests

app = Flask(__name__)

# Open-Meteo API endpoints
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Weather code map
WMO_CODE = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
    95: "Thunderstorm", 96: "Thunderstorm + slight hail", 99: "Thunderstorm + heavy hail"
}

def get_coordinates(city):
    """Convert city name to latitude & longitude."""
    r = requests.get(GEOCODE_URL, params={"name": city, "count": 1})
    data = r.json()
    if not data.get("results"):
        return None
    res = data["results"][0]
    return res["latitude"], res["longitude"], res.get("country")

def get_weather(lat, lon):
    """Fetch current + 7-day forecast weather data."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weathercode,windspeed_10m",
        "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum,weathercode",
        "timezone": "auto"
    }
    r = requests.get(FORECAST_URL, params=params)
    data = r.json()
    
    if "current" not in data:
        return None
    
    # Current weather
    current = data["current"]
    current_weather = {
        "temperature": current.get("temperature_2m"),
        "feels_like": current.get("apparent_temperature"),
        "humidity": current.get("relative_humidity_2m"),
        "precipitation": current.get("precipitation"),
        "windspeed": current.get("windspeed_10m"),
        "description": WMO_CODE.get(current.get("weathercode"), "Unknown"),
        "time": current.get("time")
    }

    # 7-day forecast
    daily = data.get("daily", {})
    forecast = []
    for i in range(len(daily.get("time", []))):
        forecast.append({
            "date": daily["time"][i],
            "tmin": daily["temperature_2m_min"][i],
            "tmax": daily["temperature_2m_max"][i],
            "precip": daily["precipitation_sum"][i],
            "desc": WMO_CODE.get(daily["weathercode"][i], "Unknown")
        })

    return {"current": current_weather, "forecast": forecast}

@app.route("/", methods=["GET", "POST"])
def index():
    weather = None
    error = None
    city = None
    country = None
    if request.method == "POST":
        city = request.form.get("city")
        coords = get_coordinates(city)
        if not coords:
            error = "City not found."
        else:
            lat, lon, country = coords
            weather = get_weather(lat, lon)
            if not weather:
                error = "Could not fetch weather data."
    return render_template("index.html", weather=weather, city=city, country=country, error=error)

if __name__ == "__main__":
    app.run(debug=True)

