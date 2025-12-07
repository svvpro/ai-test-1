"""
Script to get weather data for Vinnytsia region, Ukraine.
Uses free APIs: wttr.in and Open-Meteo (no API keys required).
"""

from flask import Flask, render_template, request
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from datetime import datetime

app = Flask(__name__)

CITIES = [
    "Kyiv", "Kharkiv", "Lviv", "Dnipro", "Odesa", 
    "Vinnytsia", "Zaporizhzhia", "Ivano-Frankivsk", "Chernivtsi", "Poltava"
]

CITY_COORDINATES = {
    "Kyiv": {"lat": 50.4501, "lon": 30.5234},
    "Kharkiv": {"lat": 49.9935, "lon": 36.2304},
    "Lviv": {"lat": 49.8397, "lon": 24.0297},
    "Dnipro": {"lat": 48.4647, "lon": 35.0462},
    "Odesa": {"lat": 46.4825, "lon": 30.7233},
    "Vinnytsia": {"lat": 49.2331, "lon": 28.4682},
    "Zaporizhzhia": {"lat": 47.8388, "lon": 35.1396},
    "Ivano-Frankivsk": {"lat": 48.9226, "lon": 24.7111},
    "Chernivtsi": {"lat": 48.2909, "lon": 25.9345},
    "Poltava": {"lat": 49.5883, "lon": 34.5514}
}


def get_retry_session(
    retries: int = 3,
    backoff_factor: float = 1,
    status_forcelist: tuple = (500, 502, 503, 504)
) -> requests.Session:
    """
    Create a requests Session with retry logic.
    """
    session = requests.Session()
    retry = Retry(
        total=retries,
        read=retries,
        connect=retries,
        backoff_factor=backoff_factor,
        status_forcelist=status_forcelist,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def get_weather_openmeteo(lat: float, lon: float, city_name: str) -> dict:
    """
    Get weather data via Open-Meteo API.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": [
            "temperature_2m",
            "relative_humidity_2m", 
            "apparent_temperature",
            "precipitation",
            "weather_code",
            "cloud_cover",
            "pressure_msl",
            "wind_speed_10m",
            "wind_direction_10m"
        ],
        "daily": [
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "weather_code"
        ],
        "timezone": "auto",
        "forecast_days": 3
    }
    
    session = get_retry_session()

    try:
        response = session.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        current = data["current"]
        daily = data["daily"]
        
        # WMO weather codes interpretation
        weather_codes = {
            0: "Clear sky",
            1: "Mainly clear",
            2: "Partly cloudy", 
            3: "Overcast",
            45: "Fog",
            48: "Depositing rime fog",
            51: "Light drizzle",
            53: "Moderate drizzle",
            55: "Dense drizzle",
            56: "Light freezing drizzle",
            57: "Dense freezing drizzle",
            61: "Slight rain",
            63: "Moderate rain",
            65: "Heavy rain",
            66: "Light freezing rain",
            67: "Heavy freezing rain",
            71: "Slight snow",
            73: "Moderate snow",
            75: "Heavy snow",
            77: "Snow grains",
            80: "Slight rain showers",
            81: "Moderate rain showers",
            82: "Violent rain showers",
            85: "Slight snow showers",
            86: "Heavy snow showers",
            95: "Thunderstorm",
            96: "Thunderstorm with slight hail",
            99: "Thunderstorm with heavy hail"
        }
        
        weather_desc = weather_codes.get(current["weather_code"], f"Code: {current['weather_code']}")
        
        # Build 3-day forecast
        forecast = []
        for i in range(len(daily["time"])):
            forecast.append({
                "date": daily["time"][i],
                "max_temp_C": daily["temperature_2m_max"][i],
                "min_temp_C": daily["temperature_2m_min"][i],
                "precipitation_mm": daily["precipitation_sum"][i],
                "weather": weather_codes.get(daily["weather_code"][i], f"Code: {daily['weather_code'][i]}")
            })
        
        return {
            "source": "Open-Meteo",
            "city": city_name,
            "coordinates": {"latitude": lat, "longitude": lon},
            "current_weather": {
                "temperature_C": current["temperature_2m"],
                "feels_like_C": current["apparent_temperature"],
                "humidity_%": current["relative_humidity_2m"],
                "description": weather_desc,
                "precipitation_mm": current["precipitation"],
                "cloudcover_%": current["cloud_cover"],
                "pressure_hPa": current["pressure_msl"],
                "wind_kmh": current["wind_speed_10m"],
                "wind_direction_deg": current["wind_direction_10m"],
                "time": current["time"]
            },
            "forecast_3_days": forecast
        }
    except requests.RequestException as e:
        return {"error": f"Failed to get data: {e}"}


@app.route("/", methods=["GET", "POST"])
def index():
    weather_data = None
    error = None
    selected_city = "Vinnytsia"
    
    if request.method == "POST":
        selected_city = request.form.get("city")
    
    if selected_city in CITY_COORDINATES:
        coords = CITY_COORDINATES[selected_city]
        weather_data = get_weather_openmeteo(coords["lat"], coords["lon"], selected_city)
        if "error" in weather_data:
            error = weather_data["error"]
            weather_data = None
            
    return render_template(
        "index.html", 
        cities=CITIES, 
        selected_city=selected_city, 
        weather=weather_data, 
        error=error
    )


if __name__ == "__main__":
    print("Starting Weather App...")
    print("Open http://127.0.0.1:5000 in your browser")
    app.run(debug=True, port=5000)
