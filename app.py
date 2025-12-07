"""
Script to get weather data for Vinnytsia region, Ukraine.
Uses free APIs: wttr.in and Open-Meteo (no API keys required).
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from datetime import datetime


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


def get_weather_wttr(city: str = "Vinnytsia") -> dict:
    """
    Get weather data via wttr.in API.
    Simple and fast method without registration.
    """
    url = f"https://wttr.in/{city}?format=j1&lang=en"
    session = get_retry_session()
    
    try:
        response = session.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()
        
        current = data["current_condition"][0]
        
        return {
            "source": "wttr.in",
            "city": city,
            "temperature_C": current["temp_C"],
            "feels_like_C": current["FeelsLikeC"],
            "humidity_%": current["humidity"],
            "description": current["weatherDesc"][0]["value"],
            "wind_kmh": current["windspeedKmph"],
            "wind_direction": current["winddir16Point"],
            "pressure_mb": current["pressure"],
            "visibility_km": current["visibility"],
            "cloudcover_%": current["cloudcover"],
            "observation_time": current["observation_time"]
        }
    except requests.RequestException as e:
        return {"error": f"Failed to get data: {e}"}


def get_weather_openmeteo(lat: float = 49.2331, lon: float = 28.4682) -> dict:
    """
    Get weather data via Open-Meteo API.
    Default coordinates are for Vinnytsia, Ukraine.
    Provides detailed information and forecast.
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
        "timezone": "Europe/Kiev",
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
            89: "Light drizzle",
            51: "Light drizzle",
            53: "Moderate drizzle",
            55: "Dense drizzle",
            61: "Slight rain",
            63: "Moderate rain",
            65: "Heavy rain",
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
            "city": "Vinnytsia",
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


def get_text_weather(city: str = "Vinnytsia") -> str:
    """
    Get nicely formatted weather in text format (ASCII art).
    """
    url = f"https://wttr.in/{city}?lang=en"
    session = get_retry_session()
    
    try:
        response = session.get(url, headers={"User-Agent": "curl"}, timeout=15)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        return f"Error: {e}"


def print_weather_report():
    """Print full weather report."""
    print("=" * 60)
    print("  WEATHER IN VINNYTSIA, UKRAINE")
    print("=" * 60)
    print(f"Request time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Data from wttr.in
    print("Data from wttr.in:")
    print("-" * 40)
    wttr_data = get_weather_wttr("Vinnytsia")
    if "error" not in wttr_data:
        for key, value in wttr_data.items():
            if key != "source":
                print(f"  {key}: {value}")
    else:
        print(f"  {wttr_data['error']}")
    print()
    
    # Data from Open-Meteo
    print("Data from Open-Meteo:")
    print("-" * 40)
    meteo_data = get_weather_openmeteo()
    if "error" not in meteo_data:
        print("  Current weather:")
        current = meteo_data["current_weather"]
        for key, value in current.items():
            print(f"    {key}: {value}")
        
        print("\n  3-day forecast:")
        for day in meteo_data["forecast_3_days"]:
            print(f"    {day['date']}: {day['weather']}, "
                  f"{day['min_temp_C']}C - {day['max_temp_C']}C, "
                  f"precipitation: {day['precipitation_mm']} mm")
    else:
        print(f"  {meteo_data['error']}")
    print()
    
    print("=" * 60)


if __name__ == "__main__":
    print_weather_report()
    
    # Also get text version (ASCII art)
    print("\nASCII weather view:")
    print(get_text_weather("Vinnytsia"))
