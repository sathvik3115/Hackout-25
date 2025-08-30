"""
Real-time Data Fetchers for Coastal Threat Alert System
Fetches data from various APIs and sources for coastal monitoring
"""

import os
import asyncio
import aiohttp
import requests
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from django.conf import settings
from django.core.cache import cache
import pandas as pd
import numpy as np
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)

class DataSource(Enum):
    OPENWEATHER = "openweather"
    NOAA_TIDES = "noaa_tides"
    NOAA_NDBC = "noaa_ndbc"
    STORMGLASS = "stormglass"
    USGS_EARTHQUAKE = "usgs_earthquake"
    MARINETRAFFIC = "marinetraffic"
    NEWSAPI = "newsapi"
    TWITTER = "twitter"
    EONET = "eonet"

@dataclass
class WeatherData:
    temperature: float
    humidity: float
    wind_speed: float
    wind_direction: float
    pressure: float
    visibility: float
    timestamp: datetime
    location: str

@dataclass
class TideData:
    water_level: float
    tide_prediction: float
    current_speed: float
    timestamp: datetime
    station_id: str

@dataclass
class BuoyData:
    wave_height: float
    wind_speed: float
    air_temperature: float
    water_temperature: float
    pressure: float
    timestamp: datetime
    buoy_id: str

@dataclass
class EarthquakeData:
    magnitude: float
    depth: float
    latitude: float
    longitude: float
    timestamp: datetime
    location: str

@dataclass
class VesselData:
    vessel_id: str
    vessel_name: str
    latitude: float
    longitude: float
    speed: float
    heading: float
    vessel_type: str
    timestamp: datetime

class BaseDataFetcher:
    """Base class for data fetchers with common functionality"""
    
    def __init__(self):
        self.session = None
        self.cache_timeout = 300  # 5 minutes default cache
        
    async def get_session(self):
        """Get or create aiohttp session"""
        if self.session is None:
            self.session = aiohttp.ClientSession()
        return self.session
    
    async def close_session(self):
        """Close aiohttp session"""
        if self.session:
            await self.session.close()
            self.session = None
    
    def get_cached_data(self, key: str) -> Optional[Dict]:
        """Get data from cache"""
        return cache.get(key)
    
    def set_cached_data(self, key: str, data: Dict, timeout: int = None):
        """Set data in cache"""
        timeout = timeout or self.cache_timeout
        cache.set(key, data, timeout)
    
    async def make_request(self, url: str, params: Dict = None, headers: Dict = None) -> Dict:
        """Make HTTP request with error handling"""
        try:
            session = await self.get_session()
            async with session.get(url, params=params, headers=headers) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"API request failed: {response.status} - {url}")
                    return {}
        except Exception as e:
            logger.error(f"Error making request to {url}: {str(e)}")
            return {}

class OpenWeatherFetcher(BaseDataFetcher):
    """Fetches weather data from OpenWeatherMap API"""
    
    def __init__(self):
        super().__init__()
        self.api_key = os.getenv('OPENWEATHER_API_KEY')
        self.base_url = "https://api.openweathermap.org/data/2.5"
        
    async def get_current_weather(self, lat: float, lon: float) -> Optional[WeatherData]:
        """Get current weather data for a location"""
        cache_key = f"weather_{lat}_{lon}"
        cached_data = self.get_cached_data(cache_key)
        
        if cached_data:
            return WeatherData(**cached_data)
        
        if not self.api_key:
            logger.warning("OpenWeather API key not configured")
            return None
        
        url = f"{self.base_url}/weather"
        params = {
            'lat': lat,
            'lon': lon,
            'appid': self.api_key,
            'units': 'metric'
        }
        
        data = await self.make_request(url, params=params)
        
        if data and 'main' in data:
            weather_data = WeatherData(
                temperature=data['main']['temp'],
                humidity=data['main']['humidity'],
                wind_speed=data['wind']['speed'],
                wind_direction=data['wind']['deg'],
                pressure=data['main']['pressure'],
                visibility=data.get('visibility', 0) / 1000,  # Convert to km
                timestamp=datetime.fromtimestamp(data['dt']),
                location=data['name']
            )
            
            self.set_cached_data(cache_key, weather_data.__dict__)
            return weather_data
        
        return None

class NOAATidesFetcher(BaseDataFetcher):
    """Fetches tide data from NOAA Tides & Currents API"""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
        
    async def get_water_levels(self, station_id: str) -> Optional[TideData]:
        """Get water level data for a station"""
        cache_key = f"tides_{station_id}"
        cached_data = self.get_cached_data(cache_key)
        
        if cached_data:
            return TideData(**cached_data)
        
        params = {
            'station': station_id,
            'product': 'water_level',
            'datum': 'MLLW',
            'time_zone': 'lst_ldt',
            'units': 'metric',
            'format': 'json',
            'range': '24'
        }
        
        data = await self.make_request(self.base_url, params=params)
        
        if data and 'data' in data and data['data']:
            latest_data = data['data'][0]
            tide_data = TideData(
                water_level=float(latest_data['v']),
                tide_prediction=0,  # Would need separate API call
                current_speed=0,    # Would need separate API call
                timestamp=datetime.strptime(latest_data['t'], '%Y-%m-%d %H:%M'),
                station_id=station_id
            )
            
            self.set_cached_data(cache_key, tide_data.__dict__)
            return tide_data
        
        return None

class NOAABuoyFetcher(BaseDataFetcher):
    """Fetches buoy data from NOAA NDBC"""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.ndbc.noaa.gov/data/realtime2"
        
    async def get_buoy_data(self, buoy_id: str) -> Optional[BuoyData]:
        """Get buoy data for a specific buoy"""
        cache_key = f"buoy_{buoy_id}"
        cached_data = self.get_cached_data(cache_key)
        
        if cached_data:
            return BuoyData(**cached_data)
        
        url = f"{self.base_url}/{buoy_id}.txt"
        
        try:
            session = await self.get_session()
            async with session.get(url) as response:
                if response.status == 200:
                    text_data = await response.text()
                    lines = text_data.strip().split('\n')
                    
                    # Parse NDBC text format
                    if len(lines) > 2:
                        data_line = lines[-1].split()
                        if len(data_line) >= 15:
                            buoy_data = BuoyData(
                                wave_height=float(data_line[3]) if data_line[3] != 'MM' else 0,
                                wind_speed=float(data_line[7]) if data_line[7] != 'MM' else 0,
                                air_temperature=float(data_line[8]) if data_line[8] != 'MM' else 0,
                                water_temperature=float(data_line[9]) if data_line[9] != 'MM' else 0,
                                pressure=float(data_line[10]) if data_line[10] != 'MM' else 0,
                                timestamp=datetime.now(),  # NDBC doesn't provide timestamp in text format
                                buoy_id=buoy_id
                            )
                            
                            self.set_cached_data(cache_key, buoy_data.__dict__)
                            return buoy_data
        except Exception as e:
            logger.error(f"Error fetching buoy data for {buoy_id}: {str(e)}")
        
        return None

class USGSEarthquakeFetcher(BaseDataFetcher):
    """Fetches earthquake data from USGS API"""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://earthquake.usgs.gov/fdsnws/event/1/query"
        
    async def get_recent_earthquakes(self, min_magnitude: float = 4.0, 
                                   hours: int = 24) -> List[EarthquakeData]:
        """Get recent earthquakes"""
        cache_key = f"earthquakes_{min_magnitude}_{hours}"
        cached_data = self.get_cached_data(cache_key)
        
        if cached_data:
            return [EarthquakeData(**eq) for eq in cached_data]
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)
        
        params = {
            'format': 'geojson',
            'starttime': start_time.strftime('%Y-%m-%dT%H:%M:%S'),
            'endtime': end_time.strftime('%Y-%m-%dT%H:%M:%S'),
            'minmagnitude': min_magnitude
        }
        
        data = await self.make_request(self.base_url, params=params)
        
        earthquakes = []
        if data and 'features' in data:
            for feature in data['features']:
                props = feature['properties']
                coords = feature['geometry']['coordinates']
                
                earthquake = EarthquakeData(
                    magnitude=props['mag'],
                    depth=coords[2],
                    latitude=coords[1],
                    longitude=coords[0],
                    timestamp=datetime.fromtimestamp(props['time'] / 1000),
                    location=props['place']
                )
                earthquakes.append(earthquake)
        
        if earthquakes:
            self.set_cached_data(cache_key, [eq.__dict__ for eq in earthquakes])
        
        return earthquakes

class MarineTrafficFetcher(BaseDataFetcher):
    """Fetches vessel data from MarineTraffic API"""
    
    def __init__(self):
        super().__init__()
        self.api_key = os.getenv('MARINETRAFFIC_API_KEY')
        self.base_url = "https://services.marinetraffic.com/api"
        
    async def get_vessels_in_area(self, lat_min: float, lat_max: float, 
                                 lon_min: float, lon_max: float) -> List[VesselData]:
        """Get vessels in a specific area"""
        cache_key = f"vessels_{lat_min}_{lat_max}_{lon_min}_{lon_max}"
        cached_data = self.get_cached_data(cache_key)
        
        if cached_data:
            return [VesselData(**vessel) for vessel in cached_data]
        
        if not self.api_key:
            logger.warning("MarineTraffic API key not configured")
            return []
        
        params = {
            'protocol': 'jsono',
            'apikey': self.api_key,
            'area': f"{lat_min},{lat_max},{lon_min},{lon_max}"
        }
        
        data = await self.make_request(f"{self.base_url}/exportvessels", params=params)
        
        vessels = []
        if data and 'DATA' in data:
            for vessel_data in data['DATA']:
                vessel = VesselData(
                    vessel_id=str(vessel_data[0]),
                    vessel_name=vessel_data[1],
                    latitude=float(vessel_data[2]),
                    longitude=float(vessel_data[3]),
                    speed=float(vessel_data[4]) if vessel_data[4] else 0,
                    heading=float(vessel_data[5]) if vessel_data[5] else 0,
                    vessel_type=vessel_data[6],
                    timestamp=datetime.now()
                )
                vessels.append(vessel)
        
        if vessels:
            self.set_cached_data(cache_key, [v.__dict__ for v in vessels])
        
        return vessels

class NewsAPIFetcher(BaseDataFetcher):
    """Fetches news data from NewsAPI"""
    
    def __init__(self):
        super().__init__()
        self.api_key = os.getenv('NEWS_API_KEY')
        self.base_url = "https://newsapi.org/v2"
        
    async def get_coastal_news(self, keywords: List[str] = None) -> List[Dict]:
        """Get news related to coastal issues"""
        cache_key = f"coastal_news_{'_'.join(keywords or [])}"
        cached_data = self.get_cached_data(cache_key)
        
        if cached_data:
            return cached_data
        
        if not self.api_key:
            logger.warning("NewsAPI key not configured")
            return []
        
        keywords = keywords or ['coastal', 'storm', 'tsunami', 'erosion', 'pollution']
        query = ' OR '.join(keywords)
        
        params = {
            'q': query,
            'apiKey': self.api_key,
            'language': 'en',
            'sortBy': 'publishedAt',
            'pageSize': 20
        }
        
        data = await self.make_request(f"{self.base_url}/everything", params=params)
        
        news_articles = []
        if data and 'articles' in data:
            for article in data['articles']:
                news_articles.append({
                    'title': article['title'],
                    'description': article['description'],
                    'url': article['url'],
                    'published_at': article['publishedAt'],
                    'source': article['source']['name']
                })
        
        if news_articles:
            self.set_cached_data(cache_key, news_articles)
        
        return news_articles

class EONETFetcher(BaseDataFetcher):
    """Fetches natural events from NASA EONET API"""
    
    def __init__(self):
        super().__init__()
        self.base_url = "https://eonet.sci.gsfc.nasa.gov/api/v3"
        
    async def get_natural_events(self, days: int = 7) -> List[Dict]:
        """Get natural events from the last N days"""
        cache_key = f"eonet_events_{days}"
        cached_data = self.get_cached_data(cache_key)
        
        if cached_data:
            return cached_data
        
        params = {
            'days': days,
            'status': 'open'
        }
        
        data = await self.make_request(f"{self.base_url}/events", params=params)
        
        events = []
        if data and 'events' in data:
            for event in data['events']:
                events.append({
                    'id': event['id'],
                    'title': event['title'],
                    'description': event['description'],
                    'category': event['categories'][0]['title'],
                    'geometry': event['geometry'],
                    'sources': event['sources']
                })
        
        if events:
            self.set_cached_data(cache_key, events)
        
        return events

class DataAggregator:
    """Aggregates data from multiple sources"""
    
    def __init__(self):
        self.fetchers = {
            DataSource.OPENWEATHER: OpenWeatherFetcher(),
            DataSource.NOAA_TIDES: NOAATidesFetcher(),
            DataSource.NOAA_NDBC: NOAABuoyFetcher(),
            DataSource.USGS_EARTHQUAKE: USGSEarthquakeFetcher(),
            DataSource.MARINETRAFFIC: MarineTrafficFetcher(),
            DataSource.NEWSAPI: NewsAPIFetcher(),
            DataSource.EONET: EONETFetcher()
        }
    
    async def get_comprehensive_data(self, lat: float, lon: float, 
                                   radius_km: float = 100) -> Dict[str, Any]:
        """Get comprehensive data for a location"""
        try:
            # Calculate bounding box for vessel data
            lat_min = lat - (radius_km / 111.32)  # Approximate km to degrees
            lat_max = lat + (radius_km / 111.32)
            lon_min = lon - (radius_km / (111.32 * np.cos(np.radians(lat))))
            lon_max = lon + (radius_km / (111.32 * np.cos(np.radians(lat))))
            
            # Fetch data concurrently
            tasks = [
                self.fetchers[DataSource.OPENWEATHER].get_current_weather(lat, lon),
                self.fetchers[DataSource.USGS_EARTHQUAKE].get_recent_earthquakes(),
                self.fetchers[DataSource.MARINETRAFFIC].get_vessels_in_area(lat_min, lat_max, lon_min, lon_max),
                self.fetchers[DataSource.NEWSAPI].get_coastal_news(),
                self.fetchers[DataSource.EONET].get_natural_events()
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            return {
                'weather': results[0] if not isinstance(results[0], Exception) else None,
                'earthquakes': results[1] if not isinstance(results[1], Exception) else [],
                'vessels': results[2] if not isinstance(results[2], Exception) else [],
                'news': results[3] if not isinstance(results[3], Exception) else [],
                'natural_events': results[4] if not isinstance(results[4], Exception) else [],
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error aggregating data: {str(e)}")
            return {}
    
    async def close_all_sessions(self):
        """Close all fetcher sessions"""
        for fetcher in self.fetchers.values():
            await fetcher.close_session()

# Global aggregator instance
data_aggregator = DataAggregator()
