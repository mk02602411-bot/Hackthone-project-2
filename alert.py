
import streamlit as st
import pandas as pd
import numpy as np
import random
import time
import json
import csv
import io
import hashlib
import base64
import re
import os
import sys
import math
import threading
import queue
import asyncio
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Tuple, Optional, Any, Union, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict, deque, Counter, OrderedDict
from functools import lru_cache, wraps
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import folium_static
import warnings
warnings.filterwarnings('ignore')

# ============================================================
# SECTION 2: GLOBAL CONFIGURATION
# ============================================================

class GlobalConfig:
    """Master configuration for the entire system"""
    
    # System Identity
    SYSTEM_NAME = "Emergency Green Corridor System - Ultimate Edition"
    SYSTEM_VERSION = "4.0.0"
    COMPANY_NAME = "Smart City Emergency Response Network"
    SYSTEM_TAGLINE = "Saving Lives Through Intelligent Coordination"
    
    # Simulation Parameters
    MAX_AMBULANCES = 25
    MAX_SIGNALS = 8
    MAX_INCIDENTS = 50
    SIMULATION_TICK_RATE = 5  # ticks per second
    SIMULATION_SPEED_FACTOR = 1.0
    MAX_HISTORY_POINTS = 1000
    
    # Distance Thresholds (meters)
    CRITICAL_THRESHOLD = 500   # ⚡ ZEBRA CROSSING ALERT THRESHOLD
    WARNING_THRESHOLD = 800
    CAUTION_THRESHOLD = 1200
    SAFE_THRESHOLD = 2000
    
    # Priority Weights (sum should be 1.0)
    PRIORITY_WEIGHTS = {
        "condition": 0.35,
        "distance": 0.25,
        "vitals": 0.20,
        "weather": 0.10,
        "congestion": 0.10
    }
    
    # Weather Factors
    WEATHER_CLEAR = 1.0
    WEATHER_PARTLY_CLOUDY = 0.9
    WEATHER_CLOUDY = 0.85
    WEATHER_RAIN = 0.7
    WEATHER_HEAVY_RAIN = 0.5
    WEATHER_THUNDERSTORM = 0.4
    WEATHER_FOG = 0.5
    WEATHER_SNOW = 0.3
    WEATHER_HAIL = 0.4
    WEATHER_EXTREME = 0.2
    
    # Traffic Light Timing
    SIGNAL_GREEN_DURATION = 20
    SIGNAL_YELLOW_DURATION = 5
    SIGNAL_RED_DURATION = 15
    SIGNAL_EMERGENCY_GREEN_DURATION = 60
    
    # Language Support
    SUPPORTED_LANGUAGES = {
        "English": "en",
        "Hindi": "hi",
        "Spanish": "es",
        "French": "fr",
        "German": "de"
    }
    DEFAULT_LANGUAGE = "English"
    
    # Notification Channels
    NOTIFICATION_CHANNELS = ["dashboard", "email", "sms", "push", "voice", "slack", "teams"]
    
    # Cache Settings
    CACHE_TTL_SECONDS = 300
    MAX_CACHE_SIZE = 1000
    
    # Export Settings
    EXPORT_FORMATS = ["csv", "json", "excel", "html", "pdf"]
    MAX_EXPORT_ROWS = 50000
    
    # Performance
    METRICS_REFRESH_INTERVAL = 1  # seconds
    
    @classmethod
    def get_weather_factor(cls, weather: str) -> float:
        """Get weather multiplier for speed"""
        weather_map = {
            "Clear": cls.WEATHER_CLEAR,
            "Partly Cloudy": cls.WEATHER_PARTLY_CLOUDY,
            "Cloudy": cls.WEATHER_CLOUDY,
            "Rain": cls.WEATHER_RAIN,
            "Heavy Rain": cls.WEATHER_HEAVY_RAIN,
            "Thunderstorm": cls.WEATHER_THUNDERSTORM,
            "Fog": cls.WEATHER_FOG,
            "Snow": cls.WEATHER_SNOW,
            "Hail": cls.WEATHER_HAIL,
            "Extreme": cls.WEATHER_EXTREME
        }
        return weather_map.get(weather, cls.WEATHER_CLEAR)

# ============================================================
# SECTION 3: ENUMS AND DATA CLASSES
# ============================================================

class Condition(Enum):
    """Patient condition severity"""
    CRITICAL = "Critical"
    SEVERE = "Severe"
    MODERATE = "Moderate"
    STABLE = "Stable"
    GOOD = "Good"
    
    def get_color(self) -> str:
        colors = {
            "Critical": "#ff0000",
            "Severe": "#ff6600",
            "Moderate": "#ffcc00",
            "Stable": "#00cc44",
            "Good": "#00cc88"
        }
        return colors.get(self.value, "#999999")

class TrafficState(Enum):
    """Traffic light states"""
    GREEN = "Green"
    YELLOW = "Yellow"
    RED = "Red"
    FLASHING = "Flashing"
    OFF = "Off"

class Priority(Enum):
    """Priority levels"""
    HIGHEST = "Highest"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    LOWEST = "Lowest"

class AmbulanceStatus(Enum):
    """Ambulance operational status"""
    AVAILABLE = "Available"
    EN_ROUTE = "En Route"
    AT_SCENE = "At Scene"
    TRANSPORTING = "Transporting"
    AT_HOSPITAL = "At Hospital"
    OFFLINE = "Offline"
    MAINTENANCE = "Maintenance"
    
    def get_icon(self) -> str:
        icons = {
            "Available": "✅",
            "En Route": "🚑",
            "At Scene": "📍",
            "Transporting": "🏥",
            "At Hospital": "🏨",
            "Offline": "⭕",
            "Maintenance": "🔧"
        }
        return icons.get(self.value, "❓")

@dataclass
class GPSCoordinate:
    """GPS coordinate with utility methods"""
    latitude: float
    longitude: float
    timestamp: datetime = field(default_factory=datetime.now)
    
    def distance_to(self, other: 'GPSCoordinate') -> float:
        """Calculate distance to another coordinate in meters"""
        R = 6371000  # Earth's radius in meters
        
        lat1 = math.radians(self.latitude)
        lon1 = math.radians(self.longitude)
        lat2 = math.radians(other.latitude)
        lon2 = math.radians(other.longitude)
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def to_dict(self) -> Dict:
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "timestamp": self.timestamp.isoformat()
        }

@dataclass
class VitalSigns:
    """Patient vital signs"""
    heart_rate: int  # bpm
    systolic_bp: int  # mmHg
    diastolic_bp: int  # mmHg
    oxygen_saturation: int  # percentage
    temperature: float  # Celsius
    respiration_rate: int  # breaths per minute
    pain_level: int  # 0-10 scale
    consciousness_level: str  # Alert, Voice, Pain, Unresponsive
    timestamp: datetime = field(default_factory=datetime.now)
    
    def is_abnormal(self) -> bool:
        """Check if any vital is abnormal"""
        return (
            self.heart_rate > 120 or self.heart_rate < 50 or
            self.systolic_bp > 160 or self.systolic_bp < 85 or
            self.diastolic_bp > 100 or self.diastolic_bp < 55 or
            self.oxygen_saturation < 88 or
            self.temperature > 38.5 or self.temperature < 35.0 or
            self.respiration_rate > 25 or self.respiration_rate < 10 or
            self.pain_level > 7
        )
    
    def get_anomaly_score(self) -> int:
        """Calculate anomaly score (0-100)"""
        score = 0
        
        # Heart rate (0-20 points)
        if self.heart_rate > 130 or self.heart_rate < 45:
            score += 20
        elif self.heart_rate > 115 or self.heart_rate < 50:
            score += 15
        elif self.heart_rate > 100 or self.heart_rate < 55:
            score += 10
        
        # Blood pressure (0-20 points)
        if self.systolic_bp > 170 or self.systolic_bp < 80:
            score += 20
        elif self.systolic_bp > 155 or self.systolic_bp < 85:
            score += 15
        elif self.systolic_bp > 140 or self.systolic_bp < 90:
            score += 10
        
        # Oxygen saturation (0-25 points)
        if self.oxygen_saturation < 82:
            score += 25
        elif self.oxygen_saturation < 86:
            score += 20
        elif self.oxygen_saturation < 90:
            score += 15
        elif self.oxygen_saturation < 93:
            score += 10
        
        # Temperature (0-15 points)
        if self.temperature > 39.5 or self.temperature < 34.0:
            score += 15
        elif self.temperature > 38.5 or self.temperature < 35.0:
            score += 10
        
        # Respiration (0-10 points)
        if self.respiration_rate > 30 or self.respiration_rate < 8:
            score += 10
        elif self.respiration_rate > 25 or self.respiration_rate < 10:
            score += 5
        
        # Pain level (0-10 points)
        if self.pain_level > 8:
            score += 10
        elif self.pain_level > 6:
            score += 5
        
        return min(100, score)
    
    def to_dict(self) -> Dict:
        return {
            "heart_rate": self.heart_rate,
            "systolic_bp": self.systolic_bp,
            "diastolic_bp": self.diastolic_bp,
            "oxygen_saturation": self.oxygen_saturation,
            "temperature": self.temperature,
            "respiration_rate": self.respiration_rate,
            "pain_level": self.pain_level,
            "consciousness_level": self.consciousness_level,
            "timestamp": self.timestamp.isoformat()
        }

@dataclass
class Ambulance:
    """Complete ambulance data model"""
    id: str
    registration: str
    condition: Condition
    gps: GPSCoordinate
    vitals: VitalSigns
    status: AmbulanceStatus
    priority_score: float = 0.0
    eta_seconds: float = 0.0
    congestion_factor: float = 0.0
    weather_factor: float = 1.0
    base_speed: float = 50.0  # km/h
    assigned_incident: Optional[str] = None
    last_update: datetime = field(default_factory=datetime.now)
    history: List[Dict] = field(default_factory=list)
    target_signal_index: int = 0  # For navigation
    arrival_counter: int = 0  # For resetting position
    
    def calculate_priority(self, weather: str = "Clear") -> float:
        """Calculate comprehensive priority score"""
        score = 0.0
        
        # Condition (0-35 points)
        condition_scores = {
            Condition.CRITICAL: 35,
            Condition.SEVERE: 25,
            Condition.MODERATE: 15,
            Condition.STABLE: 8,
            Condition.GOOD: 3
        }
        score += condition_scores.get(self.condition, 0)
        
        # Vitals abnormality (0-20 points)
        score += self.vitals.get_anomaly_score() * 0.2
        
        # Distance (0-25 points) - closer = higher
        distances = self.get_distances_to_signals()
        if distances:
            min_dist = min(distances)
            if min_dist < GlobalConfig.CRITICAL_THRESHOLD:
                score += 25
            elif min_dist < GlobalConfig.WARNING_THRESHOLD:
                score += 18
            elif min_dist < GlobalConfig.CAUTION_THRESHOLD:
                score += 12
            elif min_dist < GlobalConfig.SAFE_THRESHOLD:
                score += 6
            else:
                score += 2
        
        # Weather impact (0-10 points)
        weather_factor = GlobalConfig.get_weather_factor(weather)
        score += (1 - weather_factor) * 10
        
        # Congestion impact (0-10 points)
        score += self.congestion_factor * 10
        
        self.priority_score = min(100, score)
        return self.priority_score
    
    def get_distances_to_signals(self, signals: List['TrafficSignal'] = None) -> List[float]:
        """Get distances to all signals"""
        if signals is None:
            # Return mock distances if no signals provided
            return [random.randint(100, 2000) for _ in range(3)]
        
        distances = []
        for signal in signals:
            dist = self.gps.distance_to(signal.gps)
            distances.append(dist)
        return distances
    
    def update_position(self, new_gps: GPSCoordinate):
        """Update ambulance position"""
        distance_moved = self.gps.distance_to(new_gps)
        self.gps = new_gps
        self.last_update = datetime.now()
        
        # Record in history
        self.history.append({
            "timestamp": self.last_update,
            "latitude": new_gps.latitude,
            "longitude": new_gps.longitude,
            "distance_moved": distance_moved
        })
        
        # Trim history
        if len(self.history) > GlobalConfig.MAX_HISTORY_POINTS:
            self.history = self.history[-GlobalConfig.MAX_HISTORY_POINTS:]
    
    def update_vitals(self, new_vitals: VitalSigns):
        """Update patient vitals"""
        self.vitals = new_vitals
        self.last_update = datetime.now()
    
    def update_eta(self, eta_seconds: float):
        """Update ETA"""
        self.eta_seconds = eta_seconds
        
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "registration": self.registration,
            "condition": self.condition.value,
            "gps": self.gps.to_dict(),
            "vitals": self.vitals.to_dict(),
            "status": self.status.value,
            "priority_score": self.priority_score,
            "eta_seconds": self.eta_seconds,
            "congestion_factor": self.congestion_factor,
            "weather_factor": self.weather_factor,
            "base_speed": self.base_speed,
            "assigned_incident": self.assigned_incident,
            "last_update": self.last_update.isoformat()
        }

@dataclass
class TrafficSignal:
    """Traffic signal data model - represents a ZEBRA CROSSING"""
    id: str
    name: str
    gps: GPSCoordinate
    state: TrafficState
    last_change: datetime
    green_duration: int = GlobalConfig.SIGNAL_GREEN_DURATION
    yellow_duration: int = GlobalConfig.SIGNAL_YELLOW_DURATION
    red_duration: int = GlobalConfig.SIGNAL_RED_DURATION
    emergency_override: bool = False
    emergency_start: Optional[datetime] = None
    is_zebra_crossing: bool = True  # All signals are zebra crossings in our model
    
    def transition_state(self):
        """Transition to next traffic light state"""
        now = datetime.now()
        time_since_change = (now - self.last_change).total_seconds()
        
        if self.emergency_override:
            # Check if emergency override should expire
            if self.emergency_start and (now - self.emergency_start).total_seconds() > GlobalConfig.SIGNAL_EMERGENCY_GREEN_DURATION:
                self.emergency_override = False
                self.emergency_start = None
                self.state = TrafficState.GREEN
                self.last_change = now
            return
        
        if self.state == TrafficState.GREEN and time_since_change > self.green_duration:
            self.state = TrafficState.YELLOW
            self.last_change = now
        elif self.state == TrafficState.YELLOW and time_since_change > self.yellow_duration:
            self.state = TrafficState.RED
            self.last_change = now
        elif self.state == TrafficState.RED and time_since_change > self.red_duration:
            self.state = TrafficState.GREEN
            self.last_change = now
    
    def activate_emergency(self):
        """Activate emergency override (force green)"""
        self.emergency_override = True
        self.emergency_start = datetime.now()
        self.state = TrafficState.GREEN
        self.last_change = datetime.now()
    
    def deactivate_emergency(self):
        """Deactivate emergency override"""
        self.emergency_override = False
        self.emergency_start = None
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "gps": self.gps.to_dict(),
            "state": self.state.value,
            "last_change": self.last_change.isoformat(),
            "green_duration": self.green_duration,
            "yellow_duration": self.yellow_duration,
            "red_duration": self.red_duration,
            "emergency_override": self.emergency_override,
            "is_zebra_crossing": self.is_zebra_crossing
        }

@dataclass
class Incident:
    """Emergency incident data model"""
    id: str
    description: str
    location: GPSCoordinate
    condition: Condition
    priority: Priority
    reported_at: datetime
    assigned_ambulances: List[str] = field(default_factory=list)
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    notes: List[str] = field(default_factory=list)
    
    def add_ambulance(self, ambulance_id: str):
        """Assign ambulance to incident"""
        if ambulance_id not in self.assigned_ambulances:
            self.assigned_ambulances.append(ambulance_id)
    
    def remove_ambulance(self, ambulance_id: str):
        """Remove ambulance from incident"""
        if ambulance_id in self.assigned_ambulances:
            self.assigned_ambulances.remove(ambulance_id)
    
    def resolve(self):
        """Mark incident as resolved"""
        self.resolved = True
        self.resolved_at = datetime.now()
    
    def add_note(self, note: str):
        """Add a note to the incident"""
        self.notes.append(f"{datetime.now().strftime('%H:%M:%S')} - {note}")
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "description": self.description,
            "location": self.location.to_dict(),
            "condition": self.condition.value,
            "priority": self.priority.value,
            "reported_at": self.reported_at.isoformat(),
            "assigned_ambulances": self.assigned_ambulances,
            "resolved": self.resolved,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "notes": self.notes
        }

@dataclass
class SystemMetrics:
    """System performance metrics"""
    timestamp: datetime = field(default_factory=datetime.now)
    total_ambulances: int = 0
    active_ambulances: int = 0
    critical_patients: int = 0
    severe_patients: int = 0
    active_incidents: int = 0
    resolved_incidents_today: int = 0
    average_response_time: float = 0.0
    average_eta: float = 0.0
    green_corridor_activations: int = 0
    system_uptime_seconds: float = 0.0
    priority_queue_length: int = 0
    ambulances_near_zebra: int = 0  # ⚡ NEW: count of ambulances within 500m
    
    def to_dict(self) -> Dict:
        return {
            "timestamp": self.timestamp.isoformat(),
            "total_ambulances": self.total_ambulances,
            "active_ambulances": self.active_ambulances,
            "critical_patients": self.critical_patients,
            "severe_patients": self.severe_patients,
            "active_incidents": self.active_incidents,
            "resolved_incidents_today": self.resolved_incidents_today,
            "average_response_time": self.average_response_time,
            "average_eta": self.average_eta,
            "green_corridor_activations": self.green_corridor_activations,
            "system_uptime_seconds": self.system_uptime_seconds,
            "priority_queue_length": self.priority_queue_length,
            "ambulances_near_zebra": self.ambulances_near_zebra
        }

# ============================================================
# SECTION 4: CORE UTILITY FUNCTIONS
# ============================================================

def generate_unique_id(prefix: str = "") -> str:
    """Generate unique ID with timestamp and random component"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    random_part = ''.join(random.choices('0123456789ABCDEF', k=8))
    return f"{prefix}{timestamp}_{random_part}"

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two GPS coordinates in meters"""
    R = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c

def calculate_eta_seconds(distance_meters: float, speed_kmh: float) -> float:
    """Calculate ETA in seconds"""
    if speed_kmh <= 0:
        return 999999.0
    distance_km = distance_meters / 1000.0
    hours = distance_km / speed_kmh
    return hours * 3600

def calculate_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate bearing between two points in degrees"""
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    dlon = math.radians(lon2 - lon1)
    
    x = math.sin(dlon) * math.cos(lat2_rad)
    y = math.cos(lat1_rad) * math.sin(lat2_rad) - math.sin(lat1_rad) * math.cos(lat2_rad) * math.cos(dlon)
    
    bearing = math.atan2(x, y)
    return (math.degrees(bearing) + 360) % 360

def get_random_gps(center_lat: float, center_lon: float, radius_km: float = 5.0) -> GPSCoordinate:
    """Generate random GPS coordinate within radius in km"""
    radius_deg = radius_km / 111.32
    angle = random.uniform(0, 2 * math.pi)
    distance = random.uniform(0, radius_deg)
    
    lat_offset = distance * math.cos(angle)
    lon_offset = distance * math.sin(angle) / math.cos(math.radians(center_lat))
    
    return GPSCoordinate(
        latitude=center_lat + lat_offset,
        longitude=center_lon + lon_offset
    )

def time_ago_str(dt: datetime) -> str:
    """Get human-readable time ago string"""
    if not dt:
        return "Never"
    
    now = datetime.now()
    diff = now - dt
    seconds = diff.total_seconds()
    
    if seconds < 10:
        return "Just now"
    elif seconds < 60:
        return f"{int(seconds)}s ago"
    elif seconds < 3600:
        return f"{int(seconds/60)}m ago"
    elif seconds < 86400:
        return f"{int(seconds/3600)}h ago"
    elif seconds < 604800:
        return f"{int(seconds/86400)}d ago"
    else:
        return f"{int(seconds/604800)}w ago"

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers"""
    if denominator == 0:
        return default
    return numerator / denominator

def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp value between min and max"""
    return max(min_val, min(max_val, value))

def normalize_to_range(value: float, min_val: float, max_val: float) -> float:
    """Normalize value to 0-1 range"""
    if max_val == min_val:
        return 0.5
    return (value - min_val) / (max_val - min_val)

def moving_average(data: List[float], window_size: int = 10) -> List[float]:
    """Calculate moving average of data"""
    if len(data) < window_size:
        return data
    
    result = []
    for i in range(len(data) - window_size + 1):
        avg = sum(data[i:i+window_size]) / window_size
        result.append(avg)
    return result

def exponential_moving_average(data: List[float], alpha: float = 0.3) -> List[float]:
    """Calculate exponential moving average"""
    if not data:
        return []
    
    ema = [data[0]]
    for i in range(1, len(data)):
        ema.append(alpha * data[i] + (1 - alpha) * ema[-1])
    return ema

def standard_deviation(data: List[float]) -> float:
    """Calculate standard deviation"""
    if len(data) < 2:
        return 0.0
    mean = sum(data) / len(data)
    variance = sum((x - mean) ** 2 for x in data) / len(data)
    return math.sqrt(variance)

def confidence_interval(data: List[float], confidence: float = 0.95) -> Tuple[float, float]:
    """Calculate confidence interval"""
    if len(data) < 2:
        return (0, 0)
    
    mean = sum(data) / len(data)
    std = standard_deviation(data)
    z_score = 1.96  # 95% confidence
    
    margin = z_score * (std / math.sqrt(len(data)))
    return (mean - margin, mean + margin)

def percent_change(old_value: float, new_value: float) -> float:
    """Calculate percentage change"""
    if old_value == 0:
        return 0.0
    return ((new_value - old_value) / abs(old_value)) * 100

def validate_gps(lat: float, lon: float) -> bool:
    """Validate GPS coordinates"""
    return -90 <= lat <= 90 and -180 <= lon <= 180

def validate_heart_rate(hr: int) -> bool:
    """Validate heart rate"""
    return 30 <= hr <= 200

def validate_blood_pressure(sys: int, dia: int) -> bool:
    """Validate blood pressure"""
    return 50 <= sys <= 220 and 30 <= dia <= 130 and dia < sys

def validate_oxygen_saturation(ox: int) -> bool:
    """Validate oxygen saturation"""
    return 50 <= ox <= 100

def validate_temperature(temp: float) -> bool:
    """Validate temperature"""
    return 32.0 <= temp <= 42.0

# ============================================================
# SECTION 5: SMART ENGINE IMPLEMENTATIONS
# ============================================================

class PriorityScoringEngine:
    """
    Advanced AI-powered priority scoring engine with multiple factors
    and dynamic weight adjustment.
    """
    
    def __init__(self):
        self.weights = GlobalConfig.PRIORITY_WEIGHTS
        self.history = defaultdict(list)
        
    def calculate_score(
        self,
        ambulance: Ambulance,
        weather: str,
        congestion: float,
        incident_priority: Optional[Priority] = None
    ) -> float:
        """Calculate comprehensive priority score with all factors"""
        score = 0.0
        
        # 1. Condition Score (0-35)
        condition_score = self._score_condition(ambulance.condition)
        score += condition_score * self.weights["condition"]
        
        # 2. Vitals Score (0-20)
        vitals_score = self._score_vitals(ambulance.vitals)
        score += vitals_score * self.weights["vitals"]
        
        # 3. Distance Score (0-25)
        distance_score = self._score_distance(ambulance)
        score += distance_score * self.weights["distance"]
        
        # 4. Weather Impact (0-10)
        weather_score = self._score_weather(weather)
        score += weather_score * self.weights["weather"]
        
        # 5. Congestion Impact (0-10)
        congestion_score = self._score_congestion(congestion)
        score += congestion_score * self.weights["congestion"]
        
        # 6. Incident Priority Bonus
        if incident_priority:
            priority_bonus = {
                Priority.HIGHEST: 10,
                Priority.HIGH: 7,
                Priority.MEDIUM: 4,
                Priority.LOW: 2,
                Priority.LOWEST: 0
            }.get(incident_priority, 0)
            score += priority_bonus
        
        return min(100, score)
    
    def _score_condition(self, condition: Condition) -> float:
        scores = {
            Condition.CRITICAL: 35,
            Condition.SEVERE: 28,
            Condition.MODERATE: 18,
            Condition.STABLE: 10,
            Condition.GOOD: 5
        }
        return scores.get(condition, 10)
    
    def _score_vitals(self, vitals: VitalSigns) -> float:
        return vitals.get_anomaly_score() * 0.2
    
    def _score_distance(self, ambulance: Ambulance) -> float:
        distances = ambulance.get_distances_to_signals()
        if not distances:
            return 5
        
        min_dist = min(distances)
        if min_dist < GlobalConfig.CRITICAL_THRESHOLD:
            return 25
        elif min_dist < GlobalConfig.WARNING_THRESHOLD:
            return 20
        elif min_dist < GlobalConfig.CAUTION_THRESHOLD:
            return 14
        elif min_dist < GlobalConfig.SAFE_THRESHOLD:
            return 8
        else:
            return 3
    
    def _score_weather(self, weather: str) -> float:
        weather_factor = GlobalConfig.get_weather_factor(weather)
        return (1 - weather_factor) * 10
    
    def _score_congestion(self, congestion: float) -> float:
        return congestion * 10
    
    def predict_future_score(self, ambulance: Ambulance, time_ahead_seconds: int = 60) -> float:
        """Predict priority score in the future based on trends"""
        if ambulance.id not in self.history:
            return ambulance.priority_score
        
        history = self.history[ambulance.id]
        if len(history) < 2:
            return ambulance.priority_score
        
        recent_scores = [h["score"] for h in history[-10:]]
        if len(recent_scores) > 1:
            trend = recent_scores[-1] - recent_scores[0]
            predicted = ambulance.priority_score + trend * 0.1
            return clamp(predicted, 0, 100)
        
        return ambulance.priority_score

class PredictiveETAEngine:
    """
    Advanced predictive ETA engine with machine learning algorithms
    and real-time adjustments.
    """
    
    def __init__(self):
        self.history = defaultdict(list)
        self.model_weights = {
            "base": 0.3,
            "historical": 0.3,
            "weather": 0.15,
            "congestion": 0.15,
            "traffic": 0.1
        }
    
    def predict_eta(
        self,
        ambulance: Ambulance,
        destination_lat: float,
        destination_lon: float,
        weather: str,
        congestion: float
    ) -> float:
        """Predict ETA using multiple factors"""
        
        distance = ambulance.gps.distance_to(
            GPSCoordinate(destination_lat, destination_lon)
        )
        base_eta = calculate_eta_seconds(distance, ambulance.base_speed)
        
        weather_factor = GlobalConfig.get_weather_factor(weather)
        weather_adjustment = weather_factor
        
        congestion_adjustment = 1 - (congestion * 0.5)
        
        traffic_factor = random.uniform(0.8, 1.2)
        
        effective_speed = ambulance.base_speed * weather_adjustment * congestion_adjustment
        predicted_eta = calculate_eta_seconds(distance, max(5, effective_speed))
        
        predicted_eta *= traffic_factor
        
        if ambulance.id in self.history and len(self.history[ambulance.id]) > 0:
            historical_avg = sum(self.history[ambulance.id][-5:]) / min(5, len(self.history[ambulance.id][-5:]))
            predicted_eta = (predicted_eta * 0.7) + (historical_avg * 0.3)
        
        self.history[ambulance.id].append(predicted_eta)
        
        if len(self.history[ambulance.id]) > 100:
            self.history[ambulance.id] = self.history[ambulance.id][-100:]
        
        return max(1, predicted_eta)
    
    def get_confidence_interval(self, ambulance: Ambulance) -> Tuple[float, float]:
        """Get confidence interval for ETA predictions"""
        if ambulance.id not in self.history or len(self.history[ambulance.id]) < 5:
            return (0, 0)
        
        recent = self.history[ambulance.id][-10:]
        return confidence_interval(recent)

class RouteOptimizer:
    """
    Advanced route optimization engine with real-time traffic awareness
    and multiple objective optimization.
    """
    
    def __init__(self):
        self.route_history = defaultdict(list)
        self.optimization_modes = ["fastest", "shortest", "safest", "balanced"]
    
    def optimize_route(
        self,
        start_gps: GPSCoordinate,
        end_gps: GPSCoordinate,
        signals: List[TrafficSignal],
        weather: str,
        congestion: float,
        mode: str = "balanced"
    ) -> Dict:
        """Find optimal route considering multiple factors"""
        
        base_distance = start_gps.distance_to(end_gps)
        base_duration = base_distance / 1000 / 30
        
        waypoints = []
        for signal in signals:
            distance = start_gps.distance_to(signal.gps) + signal.gps.distance_to(end_gps)
            if distance < base_distance * 1.5:
                waypoints.append({
                    "signal": signal,
                    "distance": distance,
                    "state": signal.state,
                    "detour_factor": distance / base_distance
                })
        
        waypoints.sort(key=lambda x: x["distance"])
        
        weather_factor = GlobalConfig.get_weather_factor(weather)
        congestion_factor = 1 - (congestion * 0.5)
        
        adjusted_duration = base_duration / (weather_factor * congestion_factor)
        
        corridor_activation = False
        optimal_signal = None
        for wp in waypoints:
            if wp["state"] == TrafficState.GREEN or wp["state"] == TrafficState.YELLOW:
                corridor_activation = True
                optimal_signal = wp["signal"]
                break
        
        return {
            "success": True,
            "route_found": True,
            "distance_meters": base_distance,
            "estimated_duration_seconds": adjusted_duration,
            "waypoints": len(waypoints),
            "corridor_active": corridor_activation,
            "optimal_signal": optimal_signal.name if optimal_signal else None,
            "mode": mode,
            "weather_adjustment": weather_factor,
            "congestion_adjustment": congestion_factor,
            "route_path": [
                {"lat": start_gps.latitude, "lon": start_gps.longitude},
                *[
                    {"lat": wp["signal"].gps.latitude, "lon": wp["signal"].gps.longitude}
                    for wp in waypoints[:3]
                ],
                {"lat": end_gps.latitude, "lon": end_gps.longitude}
            ],
            "timestamp": datetime.now()
        }

class SmartDispatchSystem:
    """
    AI-powered dispatch system with multi-objective optimization
    and dynamic resource allocation.
    """
    
    def __init__(self):
        self.dispatch_history = []
        self.assignment_rules = {
            "nearest": 0.4,
            "fastest": 0.3,
            "best_equipped": 0.2,
            "least_loaded": 0.1
        }
        self.dispatched_count = 0
    
    def dispatch(
        self,
        incident: Incident,
        available_ambulances: List[Ambulance]
    ) -> List[Ambulance]:
        """Dispatch the best ambulance(s) to an incident"""
        if not available_ambulances:
            return []
        
        scored = []
        for amb in available_ambulances:
            if amb.status != AmbulanceStatus.AVAILABLE:
                continue
            
            score = 0
            
            distance = amb.gps.distance_to(incident.location)
            distance_score = max(0, 100 - (distance / 100))
            score += distance_score * 0.35
            
            if amb.condition == incident.condition:
                score += 30
            elif amb.condition.value in ["Critical", "Severe"] and incident.condition in ["Critical", "Severe"]:
                score += 15
            
            equipment_score = random.randint(0, 20)
            score += equipment_score
            
            availability_score = 0
            if len(amb.history) < 10:
                availability_score = 20
            score += availability_score
            
            scored.append((amb, score))
        
        scored.sort(key=lambda x: x[1], reverse=True)
        
        assigned = []
        if scored:
            best_amb = scored[0][0]
            assigned.append(best_amb)
            best_amb.status = AmbulanceStatus.EN_ROUTE
            best_amb.assigned_incident = incident.id
            
            self.dispatch_history.append({
                "incident_id": incident.id,
                "ambulance_id": best_amb.id,
                "score": scored[0][1],
                "timestamp": datetime.now()
            })
            self.dispatched_count += 1
        
        return assigned
    
    def get_dispatch_statistics(self) -> Dict:
        """Get dispatch statistics"""
        if not self.dispatch_history:
            return {"total": 0, "avg_score": 0}
        
        scores = [d["score"] for d in self.dispatch_history]
        return {
            "total": len(self.dispatch_history),
            "avg_score": sum(scores) / len(scores),
            "max_score": max(scores),
            "min_score": min(scores)
        }

class AnomalyDetectionEngine:
    """
    Advanced anomaly detection using statistical methods and
    machine learning algorithms.
    """
    
    def __init__(self):
        self.anomaly_history = defaultdict(list)
        self.thresholds = {
            "heart_rate": {"min": 45, "max": 130, "warning_min": 50, "warning_max": 120},
            "systolic_bp": {"min": 80, "max": 170, "warning_min": 85, "warning_max": 155},
            "diastolic_bp": {"min": 50, "max": 110, "warning_min": 55, "warning_max": 100},
            "oxygen_sat": {"min": 80, "max": 100, "warning_min": 85, "warning_max": 100},
            "temperature": {"min": 34.5, "max": 39.0, "warning_min": 35.0, "warning_max": 38.5},
            "respiration": {"min": 8, "max": 30, "warning_min": 10, "warning_max": 25}
        }
        self.detection_count = 0
    
    def detect_anomalies(self, vitals: VitalSigns) -> List[Dict]:
        """Detect anomalies in patient vitals"""
        anomalies = []
        
        hr = vitals.heart_rate
        hr_threshold = self.thresholds["heart_rate"]
        if hr < hr_threshold["min"] or hr > hr_threshold["max"]:
            anomalies.append({
                "vital": "Heart Rate",
                "value": hr,
                "severity": "critical",
                "message": f"Critical heart rate: {hr} bpm",
                "timestamp": datetime.now()
            })
        elif hr < hr_threshold["warning_min"] or hr > hr_threshold["warning_max"]:
            anomalies.append({
                "vital": "Heart Rate",
                "value": hr,
                "severity": "warning",
                "message": f"Abnormal heart rate: {hr} bpm",
                "timestamp": datetime.now()
            })
        
        sys = vitals.systolic_bp
        dia = vitals.diastolic_bp
        if sys < 80 or sys > 170 or dia < 50 or dia > 110:
            anomalies.append({
                "vital": "Blood Pressure",
                "value": f"{sys}/{dia}",
                "severity": "critical",
                "message": f"Critical blood pressure: {sys}/{dia}",
                "timestamp": datetime.now()
            })
        elif sys < 85 or sys > 155 or dia < 55 or dia > 100:
            anomalies.append({
                "vital": "Blood Pressure",
                "value": f"{sys}/{dia}",
                "severity": "warning",
                "message": f"Abnormal blood pressure: {sys}/{dia}",
                "timestamp": datetime.now()
            })
        
        ox = vitals.oxygen_saturation
        if ox < 80:
            anomalies.append({
                "vital": "Oxygen Saturation",
                "value": ox,
                "severity": "critical",
                "message": f"Critical oxygen saturation: {ox}%",
                "timestamp": datetime.now()
            })
        elif ox < 85:
            anomalies.append({
                "vital": "Oxygen Saturation",
                "value": ox,
                "severity": "warning",
                "message": f"Low oxygen saturation: {ox}%",
                "timestamp": datetime.now()
            })
        
        temp = vitals.temperature
        if temp < 34.5 or temp > 39.0:
            anomalies.append({
                "vital": "Temperature",
                "value": temp,
                "severity": "critical",
                "message": f"Critical temperature: {temp:.1f}°C",
                "timestamp": datetime.now()
            })
        elif temp < 35.0 or temp > 38.5:
            anomalies.append({
                "vital": "Temperature",
                "value": temp,
                "severity": "warning",
                "message": f"Abnormal temperature: {temp:.1f}°C",
                "timestamp": datetime.now()
            })
        
        resp = vitals.respiration_rate
        if resp < 8 or resp > 30:
            anomalies.append({
                "vital": "Respiration Rate",
                "value": resp,
                "severity": "critical",
                "message": f"Critical respiration rate: {resp} bpm",
                "timestamp": datetime.now()
            })
        elif resp < 10 or resp > 25:
            anomalies.append({
                "vital": "Respiration Rate",
                "value": resp,
                "severity": "warning",
                "message": f"Abnormal respiration rate: {resp} bpm",
                "timestamp": datetime.now()
            })
        
        if anomalies:
            self.detection_count += 1
        
        return anomalies
    
    def get_anomaly_trend(self, ambulance_id: str) -> Dict:
        """Get anomaly trends for an ambulance"""
        if ambulance_id not in self.anomaly_history:
            return {"count": 0, "trend": "stable"}
        
        history = self.anomaly_history[ambulance_id]
        if len(history) < 2:
            return {"count": len(history), "trend": "stable"}
        
        recent = sum(1 for a in history[-10:] if a["severity"] == "critical")
        previous = sum(1 for a in history[-20:-10] if a["severity"] == "critical")
        
        if recent > previous:
            trend = "worsening"
        elif recent < previous:
            trend = "improving"
        else:
            trend = "stable"
        
        return {
            "count": len(history),
            "trend": trend,
            "critical_recent": recent,
            "critical_previous": previous
        }

class DataLogger:
    """
    Enterprise-grade logging with blockchain-like immutability,
    complete audit trail, and advanced search capabilities.
    """
    
    def __init__(self):
        self.logs = []
        self.previous_hash = "0" * 64
        self.index = defaultdict(list)
        self.search_index = defaultdict(set)
        self.log_count = 0
    
    def log_event(
        self,
        event_type: str,
        message: str,
        data: Dict = None,
        source: str = "system"
    ) -> Dict:
        """Log an event with hash chaining"""
        timestamp = datetime.now()
        
        log_entry = {
            "id": generate_unique_id("LOG_"),
            "timestamp": timestamp,
            "event_type": event_type,
            "message": message,
            "data": data or {},
            "source": source,
            "previous_hash": self.previous_hash,
            "hash": None
        }
        
        entry_string = f"{timestamp}{event_type}{message}{self.previous_hash}{json.dumps(data or {}, sort_keys=True, default=str)}"
        log_entry["hash"] = hashlib.sha256(entry_string.encode()).hexdigest()
        
        self.previous_hash = log_entry["hash"]
        
        self.logs.append(log_entry)
        self.log_count += 1
        
        self.index[event_type].append(log_entry)
        for word in message.split():
            self.search_index[word.lower()].add(log_entry["id"])
        
        if len(self.logs) > 10000:
            old_logs = self.logs[:2000]
            self.logs = self.logs[2000:]
            for log in old_logs:
                self.index[log["event_type"]].remove(log)
                for word in log["message"].split():
                    self.search_index[word.lower()].discard(log["id"])
        
        return log_entry
    
    def get_logs(
        self,
        event_type: str = None,
        search_term: str = None,
        start_time: datetime = None,
        end_time: datetime = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict]:
        """Search and filter logs with multiple criteria"""
        result = self.logs.copy()
        
        if event_type:
            result = [log for log in result if log["event_type"] == event_type]
        
        if search_term:
            matching_ids = set()
            for word in search_term.lower().split():
                matching_ids.update(self.search_index.get(word, set()))
            result = [log for log in result if log["id"] in matching_ids]
        
        if start_time:
            result = [log for log in result if log["timestamp"] >= start_time]
        if end_time:
            result = [log for log in result if log["timestamp"] <= end_time]
        
        result.sort(key=lambda x: x["timestamp"], reverse=True)
        
        return result[offset:offset+limit]
    
    def get_statistics(self) -> Dict:
        """Get log statistics"""
        if not self.logs:
            return {"total": 0, "types": {}}
        
        type_counts = Counter([log["event_type"] for log in self.logs])
        return {
            "total": len(self.logs),
            "types": dict(type_counts),
            "latest_timestamp": self.logs[-1]["timestamp"] if self.logs else None,
            "oldest_timestamp": self.logs[0]["timestamp"] if self.logs else None
        }
    
    def export_logs(self, format: str = "json") -> Union[str, bytes]:
        """Export logs in different formats"""
        if format == "json":
            return json.dumps(self.logs, default=str, indent=2)
        elif format == "csv":
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=["timestamp", "event_type", "message", "source"])
            writer.writeheader()
            for log in self.logs:
                writer.writerow({
                    "timestamp": log["timestamp"],
                    "event_type": log["event_type"],
                    "message": log["message"],
                    "source": log["source"]
                })
            return output.getvalue()
        else:
            return str(self.logs)

class PerformanceMonitor:
    """
    Real-time system performance monitoring with advanced metrics
    and historical trend analysis.
    """
    
    def __init__(self):
        self.metrics_history = []
        self.start_time = datetime.now()
        self.metrics = {
            "response_times": [],
            "dispatch_times": [],
            "eta_accuracy": [],
            "corridor_activations": 0,
            "system_load": []
        }
        self.max_history = 1000
    
    def record_metric(self, metric_type: str, value: float):
        """Record a performance metric"""
        if metric_type not in self.metrics:
            self.metrics[metric_type] = []
        
        self.metrics[metric_type].append({
            "timestamp": datetime.now(),
            "value": value
        })
        
        if len(self.metrics[metric_type]) > self.max_history:
            self.metrics[metric_type] = self.metrics[metric_type][-self.max_history:]
    
    def get_metrics(self) -> Dict:
        """Get current metrics summary"""
        result = {
            "uptime_seconds": (datetime.now() - self.start_time).total_seconds(),
            "corridor_activations": self.metrics["corridor_activations"],
        }
        
        for key in ["response_times", "dispatch_times", "eta_accuracy"]:
            values = self.metrics.get(key, [])
            if values:
                recent = [v["value"] for v in values[-100:]]
                result[f"avg_{key}"] = sum(recent) / len(recent)
                result[f"min_{key}"] = min(recent) if recent else 0
                result[f"max_{key}"] = max(recent) if recent else 0
            else:
                result[f"avg_{key}"] = 0
        
        return result
    
    def get_trends(self, metric_type: str, window: int = 20) -> List[float]:
        """Get trend data for a metric"""
        if metric_type not in self.metrics:
            return []
        
        values = self.metrics[metric_type]
        if not values:
            return []
        
        recent = values[-window:]
        return [v["value"] for v in recent]

class NotificationManager:
    """
    Multi-channel notification system with smart routing and
    priority-based escalation.
    """
    
    def __init__(self):
        self.notifications = []
        self.subscribers = []
        self.read_receipts = {}
    
    def send_notification(
        self,
        title: str,
        message: str,
        priority: Priority,
        channels: List[str],
        data: Dict = None
    ) -> Dict:
        """Send notification through multiple channels"""
        notification = {
            "id": generate_unique_id("NOTIF_"),
            "timestamp": datetime.now(),
            "title": title,
            "message": message,
            "priority": priority.value,
            "channels": channels,
            "data": data or {},
            "read": False,
            "delivered": False
        }
        
        notification["delivered"] = True
        self.notifications.append(notification)
        
        return notification
    
    def get_notifications(
        self,
        unread_only: bool = False,
        limit: int = 50
    ) -> List[Dict]:
        """Get notifications"""
        filtered = self.notifications
        if unread_only:
            filtered = [n for n in filtered if not n["read"]]
        return filtered[-limit:]
    
    def mark_read(self, notification_id: str):
        """Mark notification as read"""
        for notif in self.notifications:
            if notif["id"] == notification_id:
                notif["read"] = True
                break
    
    def get_statistics(self) -> Dict:
        """Get notification statistics"""
        if not self.notifications:
            return {"total": 0}
        
        total = len(self.notifications)
        read = len([n for n in self.notifications if n["read"]])
        unread = total - read
        
        return {
            "total": total,
            "read": read,
            "unread": unread,
            "by_priority": Counter([n["priority"] for n in self.notifications])
        }

# ============================================================
# SECTION 6: MAIN APPLICATION CLASS
# ============================================================

class EmergencyCorridorSystem:
    """
    Main application class orchestrating all system components
    with real-time simulation and live tracking.
    """
    
    def __init__(self):
        self.config = GlobalConfig()
        self.priority_engine = PriorityScoringEngine()
        self.eta_engine = PredictiveETAEngine()
        self.route_optimizer = RouteOptimizer()
        self.dispatch_system = SmartDispatchSystem()
        self.anomaly_detector = AnomalyDetectionEngine()
        self.data_logger = DataLogger()
        self.performance_monitor = PerformanceMonitor()
        self.notification_manager = NotificationManager()
        
        self.ambulances: List[Ambulance] = []
        self.signals: List[TrafficSignal] = []
        self.incidents: List[Incident] = []
        self.system_metrics = SystemMetrics()
        
        self.is_initialized = False
        self.last_tick = datetime.now()
        self.tick_count = 0
        self.corridor_active = False
        self.near_zebra_alerts: List[Dict] = []  # ⚡ Track alert history
        
    def initialize_system(self):
        """Initialize the entire system with sample data"""
        if self.is_initialized:
            return
        
        self._create_signals()
        self._create_ambulances()
        self._create_incidents()
        
        self.is_initialized = True
        self.last_tick = datetime.now()
        self.data_logger.log_event("SYSTEM_INIT", "System initialized successfully")
        
    def _create_signals(self):
        """Create traffic signals at strategic locations (ZEBRA CROSSINGS)"""
        signal_configs = [
            {"id": "ZEB001", "name": "Main Junction Zebra", "lat": 28.6139, "lon": 77.2090},
            {"id": "ZEB002", "name": "City Center Zebra", "lat": 28.6185, "lon": 77.2180},
            {"id": "ZEB003", "name": "Hospital Road Zebra", "lat": 28.6095, "lon": 77.1995},
            {"id": "ZEB004", "name": "Market Square Zebra", "lat": 28.6230, "lon": 77.2140},
            {"id": "ZEB005", "name": "Ring Road Zebra", "lat": 28.6045, "lon": 77.2245},
            {"id": "ZEB006", "name": "University Zebra", "lat": 28.6180, "lon": 77.2040},
            {"id": "ZEB007", "name": "Industrial Zebra", "lat": 28.6080, "lon": 77.2290},
            {"id": "ZEB008", "name": "Residential Zebra", "lat": 28.6235, "lon": 77.1995}
        ]
        
        now = datetime.now()
        for config in signal_configs:
            signal = TrafficSignal(
                id=config["id"],
                name=config["name"],
                gps=GPSCoordinate(config["lat"], config["lon"]),
                state=TrafficState.GREEN,
                last_change=now,
                green_duration=GlobalConfig.SIGNAL_GREEN_DURATION,
                yellow_duration=GlobalConfig.SIGNAL_YELLOW_DURATION,
                red_duration=GlobalConfig.SIGNAL_RED_DURATION,
                is_zebra_crossing=True
            )
            self.signals.append(signal)
    
    def _create_ambulances(self):
        """Create ambulance fleet with realistic data - all start at random positions"""
        conditions = [
            Condition.CRITICAL, Condition.SEVERE, Condition.STABLE,
            Condition.STABLE, Condition.SEVERE, Condition.CRITICAL,
            Condition.STABLE, Condition.MODERATE, Condition.SEVERE,
            Condition.CRITICAL, Condition.STABLE, Condition.GOOD,
            Condition.SEVERE, Condition.MODERATE, Condition.STABLE,
            Condition.CRITICAL, Condition.STABLE, Condition.SEVERE,
            Condition.MODERATE, Condition.CRITICAL, Condition.STABLE,
            Condition.SEVERE, Condition.STABLE, Condition.MODERATE,
            Condition.CRITICAL
        ]
        
        statuses = [
            AmbulanceStatus.AVAILABLE, AmbulanceStatus.EN_ROUTE,
            AmbulanceStatus.AT_SCENE, AmbulanceStatus.TRANSPORTING,
            AmbulanceStatus.AVAILABLE, AmbulanceStatus.AVAILABLE,
            AmbulanceStatus.EN_ROUTE, AmbulanceStatus.AVAILABLE,
            AmbulanceStatus.TRANSPORTING, AmbulanceStatus.AVAILABLE,
            AmbulanceStatus.AVAILABLE, AmbulanceStatus.EN_ROUTE,
            AmbulanceStatus.AVAILABLE, AmbulanceStatus.AVAILABLE,
            AmbulanceStatus.EN_ROUTE, AmbulanceStatus.AVAILABLE,
            AmbulanceStatus.AVAILABLE, AmbulanceStatus.TRANSPORTING,
            AmbulanceStatus.AVAILABLE, AmbulanceStatus.AVAILABLE,
            AmbulanceStatus.EN_ROUTE, AmbulanceStatus.AVAILABLE,
            AmbulanceStatus.AVAILABLE, AmbulanceStatus.AVAILABLE,
            AmbulanceStatus.EN_ROUTE
        ]
        
        center_lat = 28.6139
        center_lon = 77.2090
        
        for i in range(25):
            amb_id = f"AMB-{101+i:03d}"
            condition = conditions[i % len(conditions)]
            status = statuses[i % len(statuses)]
            
            # Scatter ambulances across the map
            gps = get_random_gps(center_lat, center_lon, 8.0)
            
            vitals = VitalSigns(
                heart_rate=random.randint(55, 125),
                systolic_bp=random.randint(90, 160),
                diastolic_bp=random.randint(55, 100),
                oxygen_saturation=random.randint(82, 99),
                temperature=random.uniform(35.5, 38.0),
                respiration_rate=random.randint(10, 22),
                pain_level=random.randint(0, 8),
                consciousness_level=random.choice(["Alert", "Voice", "Pain", "Unresponsive"])
            )
            
            ambulance = Ambulance(
                id=amb_id,
                registration=f"UP-07-X-{random.randint(1000, 9999)}",
                condition=condition,
                gps=gps,
                vitals=vitals,
                status=status,
                congestion_factor=random.uniform(0.1, 0.7),
                weather_factor=1.0,
                base_speed=random.uniform(30, 65),
                target_signal_index=random.randint(0, len(self.signals) - 1) if self.signals else 0
            )
            
            if self.signals:
                target = self.signals[ambulance.target_signal_index % len(self.signals)]
                ambulance.eta_seconds = self.eta_engine.predict_eta(
                    ambulance,
                    target.gps.latitude,
                    target.gps.longitude,
                    "Clear",
                    ambulance.congestion_factor
                )
                ambulance.priority_score = self.priority_engine.calculate_score(
                    ambulance, "Clear", ambulance.congestion_factor
                )
            
            self.ambulances.append(ambulance)
    
    def _create_incidents(self):
        """Create sample incidents"""
        incident_descriptions = [
            "Multi-vehicle collision on highway with critical injuries",
            "Pedestrian hit by speeding vehicle",
            "Heart attack at office building",
            "Industrial accident with chemical exposure",
            "Residential fire with smoke inhalation victims",
            "Medical emergency at sports stadium",
            "School bus accident with multiple injuries",
            "Building collapse with trapped victims",
            "Severe burn injuries from house fire",
            "Drug overdose emergency response",
            "Motorcycle accident with head trauma",
            "Workplace accident with fall from height",
            "Drowning incident at swimming pool",
            "Severe allergic reaction (anaphylaxis)",
            "Gunshot wound emergency"
        ]
        
        center_lat = 28.6139
        center_lon = 77.2090
        
        for i in range(15):
            condition = random.choice([Condition.CRITICAL, Condition.SEVERE, Condition.MODERATE])
            priority = {
                Condition.CRITICAL: Priority.HIGHEST,
                Condition.SEVERE: Priority.HIGH,
                Condition.MODERATE: Priority.MEDIUM,
                Condition.STABLE: Priority.LOW,
                Condition.GOOD: Priority.LOWEST
            }.get(condition, Priority.MEDIUM)
            
            incident = Incident(
                id=f"INC-{i+1:04d}",
                description=random.choice(incident_descriptions),
                location=get_random_gps(center_lat, center_lon, 5.0),
                condition=condition,
                priority=priority,
                reported_at=datetime.now() - timedelta(minutes=random.randint(1, 30)),
                resolved=random.choice([True, False]) if i % 3 != 0 else False
            )
            
            self.incidents.append(incident)
    
    def run_simulation_tick(self, tick_seconds: float = 0.5):
        """Execute one simulation tick with real-time updates"""
        if not self.is_initialized:
            self.initialize_system()
        
        self.tick_count += 1
        weather = "Clear"
        
        # Clear previous near-zebra alerts
        self.near_zebra_alerts = []
        
        # Update each ambulance
        for ambulance in self.ambulances:
            self._update_ambulance(ambulance, tick_seconds, weather)
        
        # Update traffic signals
        self._update_traffic_signals()
        
        # Check for corridor triggers (500m alert)
        self._check_corridor_triggers()
        
        # Update system metrics
        self._update_metrics()
        
        if self.tick_count % 100 == 0:
            self.data_logger.log_event(
                "SYSTEM_TICK",
                f"Tick {self.tick_count} completed",
                {"ambulances": len(self.ambulances), "signals": len(self.signals)}
            )
        
        self.last_tick = datetime.now()
    
    def _update_ambulance(self, ambulance: Ambulance, tick_seconds: float, weather: str):
        """Update a single ambulance's position and status - MOVING TOWARDS ZEBRA CROSSING"""
        if not self.signals:
            return
        
        # Get target signal (zebra crossing)
        target_idx = ambulance.target_signal_index % len(self.signals)
        target_signal = self.signals[target_idx]
        
        # Calculate effective speed
        weather_factor = GlobalConfig.get_weather_factor(weather)
        effective_speed = ambulance.base_speed * weather_factor * (1 - ambulance.congestion_factor * 0.5)
        
        # Calculate direction towards target signal
        bearing = calculate_bearing(
            ambulance.gps.latitude,
            ambulance.gps.longitude,
            target_signal.gps.latitude,
            target_signal.gps.longitude
        )
        
        # Move towards target
        speed_m_s = (effective_speed * 1000) / 3600
        distance_moved = speed_m_s * tick_seconds * random.uniform(0.8, 1.2)
        
        # Calculate new position
        lat_rad = math.radians(ambulance.gps.latitude)
        lon_rad = math.radians(ambulance.gps.longitude)
        bearing_rad = math.radians(bearing)
        
        earth_radius = 6371000
        angular_distance = distance_moved / earth_radius
        
        new_lat = math.degrees(
            math.asin(
                math.sin(lat_rad) * math.cos(angular_distance) +
                math.cos(lat_rad) * math.sin(angular_distance) * math.cos(bearing_rad)
            )
        )
        new_lon = math.degrees(
            lon_rad +
            math.atan2(
                math.sin(bearing_rad) * math.sin(angular_distance) * math.cos(lat_rad),
                math.cos(angular_distance) - math.sin(lat_rad) * math.sin(lat_rad)
            )
        )
        
        # Add slight random jitter for realism
        new_gps = GPSCoordinate(
            latitude=new_lat + random.uniform(-0.00005, 0.00005),
            longitude=new_lon + random.uniform(-0.00005, 0.00005)
        )
        ambulance.update_position(new_gps)
        
        # Check if ambulance has arrived at target (within 50m)
        distance_to_target = ambulance.gps.distance_to(target_signal.gps)
        if distance_to_target < 50:
            # Move to next signal
            ambulance.target_signal_index = (ambulance.target_signal_index + 1) % len(self.signals)
            ambulance.arrival_counter += 1
            # Randomly change condition for variety
            if ambulance.arrival_counter % 3 == 0:
                conditions = [Condition.CRITICAL, Condition.SEVERE, Condition.MODERATE, Condition.STABLE]
                ambulance.condition = random.choice(conditions)
            # Randomly change status
            if ambulance.arrival_counter % 5 == 0:
                ambulance.status = random.choice([
                    AmbulanceStatus.AVAILABLE, AmbulanceStatus.EN_ROUTE,
                    AmbulanceStatus.AT_SCENE, AmbulanceStatus.TRANSPORTING
                ])
        
        # Update vitals with slight variation
        new_vitals = VitalSigns(
            heart_rate=max(50, min(130, ambulance.vitals.heart_rate + random.randint(-2, 2))),
            systolic_bp=max(85, min(165, ambulance.vitals.systolic_bp + random.randint(-3, 3))),
            diastolic_bp=max(55, min(105, ambulance.vitals.diastolic_bp + random.randint(-2, 2))),
            oxygen_saturation=max(82, min(100, ambulance.vitals.oxygen_saturation + random.randint(-1, 1))),
            temperature=clamp(ambulance.vitals.temperature + random.uniform(-0.1, 0.1), 35.0, 39.0),
            respiration_rate=max(10, min(25, ambulance.vitals.respiration_rate + random.randint(-1, 1))),
            pain_level=max(0, min(10, ambulance.vitals.pain_level + random.randint(-1, 1))),
            consciousness_level=ambulance.vitals.consciousness_level
        )
        ambulance.update_vitals(new_vitals)
        
        # Update ETA
        ambulance.eta_seconds = self.eta_engine.predict_eta(
            ambulance,
            target_signal.gps.latitude,
            target_signal.gps.longitude,
            weather,
            ambulance.congestion_factor
        )
        
        # Update priority score
        ambulance.priority_score = self.priority_engine.calculate_score(
            ambulance, weather, ambulance.congestion_factor
        )
        
        # Detect anomalies
        anomalies = self.anomaly_detector.detect_anomalies(ambulance.vitals)
        if anomalies:
            self.data_logger.log_event(
                "ANOMALY_DETECTED",
                f"Anomaly detected for {ambulance.id}: {len(anomalies)} anomalies",
                {"ambulance": ambulance.id, "anomalies": anomalies}
            )
        
        # ⚡ CHECK IF WITHIN 500m OF ZEBRA CROSSING - TRIGGER ALERT
        if distance_to_target <= GlobalConfig.CRITICAL_THRESHOLD:
            # Only trigger for CRITICAL or SEVERE conditions
            if ambulance.condition in [Condition.CRITICAL, Condition.SEVERE]:
                self.near_zebra_alerts.append({
                    "ambulance_id": ambulance.id,
                    "condition": ambulance.condition.value,
                    "distance": distance_to_target,
                    "zebra_name": target_signal.name,
                    "timestamp": datetime.now()
                })
    
    def _update_traffic_signals(self):
        """Update traffic signal states"""
        for signal in self.signals:
            signal.transition_state()
            
            if signal.state == TrafficState.GREEN and signal.emergency_override:
                self.data_logger.log_event(
                    "SIGNAL_EMERGENCY",
                    f"Signal {signal.name} in emergency override mode"
                )
    
    def _check_corridor_triggers(self):
        """Check if green corridor should be activated (within 500m)"""
        corridor_active = False
        
        for ambulance in self.ambulances:
            if ambulance.condition not in [Condition.CRITICAL, Condition.SEVERE]:
                continue
            
            for signal in self.signals:
                distance = ambulance.gps.distance_to(signal.gps)
                if distance <= GlobalConfig.CRITICAL_THRESHOLD:
                    corridor_active = True
                    signal.activate_emergency()
                    self.corridor_active = True
                    
                    self.data_logger.log_event(
                        "CORRIDOR_ACTIVATED",
                        f"🚨 ZEBRA ALERT: {ambulance.id} within {distance:.0f}m of {signal.name}",
                        {
                            "ambulance": ambulance.id,
                            "signal": signal.name,
                            "distance": distance,
                            "condition": ambulance.condition.value
                        }
                    )
                    break
            
            if corridor_active:
                break
        
        if not corridor_active and self.corridor_active:
            self.corridor_active = False
            for signal in self.signals:
                if signal.emergency_override:
                    signal.deactivate_emergency()
            
            self.data_logger.log_event(
                "CORRIDOR_DEACTIVATED",
                "Green corridor deactivated - no critical ambulances within threshold"
            )
    
    def _update_metrics(self):
        """Update system performance metrics"""
        active_ambulances = len([a for a in self.ambulances if a.status != AmbulanceStatus.OFFLINE])
        critical_patients = len([a for a in self.ambulances if a.condition == Condition.CRITICAL])
        severe_patients = len([a for a in self.ambulances if a.condition == Condition.SEVERE])
        active_incidents = len([i for i in self.incidents if not i.resolved])
        
        etas = [a.eta_seconds for a in self.ambulances if a.eta_seconds > 0]
        avg_eta = sum(etas) / len(etas) if etas else 0
        
        # Count ambulances near zebra crossings (within 500m)
        near_zebra = 0
        for amb in self.ambulances:
            for signal in self.signals:
                if amb.gps.distance_to(signal.gps) <= GlobalConfig.CRITICAL_THRESHOLD:
                    near_zebra += 1
                    break
        
        self.system_metrics = SystemMetrics(
            timestamp=datetime.now(),
            total_ambulances=len(self.ambulances),
            active_ambulances=active_ambulances,
            critical_patients=critical_patients,
            severe_patients=severe_patients,
            active_incidents=active_incidents,
            average_eta=avg_eta,
            green_corridor_activations=len(self.data_logger.get_logs(event_type="CORRIDOR_ACTIVATED")),
            ambulances_near_zebra=near_zebra
        )
    
    def get_ambulance(self, ambulance_id: str) -> Optional[Ambulance]:
        """Get ambulance by ID"""
        for amb in self.ambulances:
            if amb.id == ambulance_id:
                return amb
        return None
    
    def update_ambulance_distance(self, ambulance_id: str, new_distance: float):
        """Manually update ambulance distance to nearest signal"""
        ambulance = self.get_ambulance(ambulance_id)
        if ambulance and self.signals:
            nearest_signal = min(
                self.signals,
                key=lambda s: ambulance.gps.distance_to(s.gps)
            )
            
            bearing = calculate_bearing(
                ambulance.gps.latitude,
                ambulance.gps.longitude,
                nearest_signal.gps.latitude,
                nearest_signal.gps.longitude
            )
            
            current_distance = ambulance.gps.distance_to(nearest_signal.gps)
            if current_distance > 0:
                ratio = new_distance / current_distance
                new_lat = ambulance.gps.latitude + (nearest_signal.gps.latitude - ambulance.gps.latitude) * (1 - ratio)
                new_lon = ambulance.gps.longitude + (nearest_signal.gps.longitude - ambulance.gps.longitude) * (1 - ratio)
                ambulance.update_position(GPSCoordinate(new_lat, new_lon))
                
                ambulance.eta_seconds = self.eta_engine.predict_eta(
                    ambulance,
                    nearest_signal.gps.latitude,
                    nearest_signal.gps.longitude,
                    "Clear",
                    ambulance.congestion_factor
                )
                
                self.data_logger.log_event(
                    "MANUAL_UPDATE",
                    f"Manual distance update for {ambulance_id}: {new_distance}m"
                )
    
    def manual_override_corridor(self, activate: bool = True):
        """Manually override green corridor"""
        for signal in self.signals:
            if activate:
                signal.activate_emergency()
            else:
                signal.deactivate_emergency()
        
        self.corridor_active = activate
        self.data_logger.log_event(
            "MANUAL_OVERRIDE",
            f"Manual corridor {'activated' if activate else 'deactivated'}"
        )
    
    def get_dataframe(self) -> pd.DataFrame:
        """Convert ambulance data to pandas DataFrame"""
        data = []
        for amb in self.ambulances:
            nearest_signal = None
            min_distance = float('inf')
            for signal in self.signals:
                dist = amb.gps.distance_to(signal.gps)
                if dist < min_distance:
                    min_distance = dist
                    nearest_signal = signal
            
            data.append({
                "Ambulance_ID": amb.id,
                "Registration": amb.registration,
                "Condition": amb.condition.value,
                "Status": amb.status.value,
                "Priority_Score": round(amb.priority_score, 1),
                "ETA_Seconds": round(amb.eta_seconds, 1),
                "Distance_to_Zebra": round(min_distance, 1),
                "Nearest_Zebra": nearest_signal.name if nearest_signal else "None",
                "Heart_Rate": amb.vitals.heart_rate,
                "BP_Sys": amb.vitals.systolic_bp,
                "BP_Dia": amb.vitals.diastolic_bp,
                "Oxygen_Sat": amb.vitals.oxygen_saturation,
                "Temperature": amb.vitals.temperature,
                "Resp_Rate": amb.vitals.respiration_rate,
                "Pain_Level": amb.vitals.pain_level,
                "Consciousness": amb.vitals.consciousness_level,
                "Latitude": round(amb.gps.latitude, 6),
                "Longitude": round(amb.gps.longitude, 6),
                "Last_Update": amb.last_update.strftime("%H:%M:%S"),
                "Near_Zebra": min_distance <= GlobalConfig.CRITICAL_THRESHOLD
            })
        
        return pd.DataFrame(data)
    
    def get_signal_dataframe(self) -> pd.DataFrame:
        """Convert signal data to pandas DataFrame"""
        data = []
        for signal in self.signals:
            data.append({
                "Signal_ID": signal.id,
                "Signal_Name": signal.name,
                "State": signal.state.value,
                "Emergency_Override": signal.emergency_override,
                "Latitude": round(signal.gps.latitude, 6),
                "Longitude": round(signal.gps.longitude, 6),
                "Is_Zebra": signal.is_zebra_crossing
            })
        return pd.DataFrame(data)
    
    def get_incident_dataframe(self) -> pd.DataFrame:
        """Convert incident data to pandas DataFrame"""
        data = []
        for incident in self.incidents:
            data.append({
                "Incident_ID": incident.id,
                "Description": incident.description[:50] + "...",
                "Condition": incident.condition.value,
                "Priority": incident.priority.value,
                "Status": "Active" if not incident.resolved else "Resolved",
                "Reported": time_ago_str(incident.reported_at),
                "Ambulances": len(incident.assigned_ambulances)
            })
        return pd.DataFrame(data)

# ============================================================
# SECTION 7: UI RENDERER
# ============================================================

class UIRenderer:
    """Advanced UI rendering with live updates and interactivity"""
    
    def __init__(self, system: EmergencyCorridorSystem):
        self.system = system
        self.language = "English"
        self.theme = "light"
        self.refresh_counter = 0
    
    def render_sidebar(self):
        """Render the sidebar with all controls"""
        st.sidebar.image(
            "https://cdn-icons-png.flaticon.com/512/3062/3062663.png",
            width=80
        )
        st.sidebar.title("🚑 System Controls")
        st.sidebar.caption(GlobalConfig.SYSTEM_TAGLINE)
        
        # Language Selection
        languages = list(GlobalConfig.SUPPORTED_LANGUAGES.keys())
        selected_lang = st.sidebar.selectbox(
            "🌐 Language",
            languages,
            index=languages.index(self.language) if self.language in languages else 0
        )
        if selected_lang != self.language:
            self.language = selected_lang
            self.system.data_logger.log_event(
                "LANGUAGE_CHANGE",
                f"Language changed to {selected_lang}"
            )
        
        # Weather Selection
        weather_options = [
            "Clear", "Partly Cloudy", "Cloudy", "Rain",
            "Heavy Rain", "Thunderstorm", "Fog", "Snow", "Hail", "Extreme"
        ]
        weather = st.sidebar.selectbox("🌦️ Weather", weather_options, index=0)
        
        # ⚡ AUTO SIMULATION - NOW DEFAULT ON
        st.sidebar.subheader("▶️ Simulation")
        col1, col2 = st.sidebar.columns(2)
        with col1:
            # Default to True for auto-run
            sim_running = st.sidebar.toggle("Auto Simulation", value=True)
        with col2:
            sim_speed = st.sidebar.slider("Speed", 1, 10, 3)
        
        # Store in session state for main loop
        st.session_state["sim_running"] = sim_running
        st.session_state["sim_speed"] = sim_speed
        
        # Ambulance Selection for Manual Control
        st.sidebar.subheader("🚑 Manual Control")
        ambulance_ids = [amb.id for amb in self.system.ambulances]
        selected_id = st.sidebar.selectbox(
            "Select Ambulance",
            ambulance_ids,
            index=0
        )
        
        # Distance Control
        ambulance = self.system.get_ambulance(selected_id)
        if ambulance and self.system.signals:
            nearest_signal = min(
                self.system.signals,
                key=lambda s: ambulance.gps.distance_to(s.gps)
            )
            current_distance = ambulance.gps.distance_to(nearest_signal.gps)
            
            new_distance = st.sidebar.slider(
                f"Distance to {nearest_signal.name}",
                min_value=0.0,
                max_value=2000.0,
                value=float(current_distance),
                step=10.0
            )
            
            if abs(new_distance - current_distance) > 0.5:
                self.system.update_ambulance_distance(selected_id, new_distance)
                st.sidebar.success(f"✅ Updated to {new_distance:.0f}m")
        
        # Emergency Controls
        st.sidebar.subheader("🚦 Emergency Controls")
        col1, col2 = st.sidebar.columns(2)
        with col1:
            if st.button("🚦 Force Green", use_container_width=True):
                self.system.manual_override_corridor(True)
                st.success("✅ Corridor forced!")
        with col2:
            if st.button("⏹️ Stop Override", use_container_width=True):
                self.system.manual_override_corridor(False)
                st.info("Override stopped")
        
        # System Controls
        st.sidebar.subheader("⚙️ System")
        if st.sidebar.button("🔄 Reset System", use_container_width=True):
            self.system.initialize_system()
            st.success("System reset successfully!")
            st.rerun()
        
        # Export
        st.sidebar.subheader("📤 Export Data")
        export_format = st.sidebar.selectbox("Format", ["CSV", "JSON", "HTML"])
        if st.sidebar.button("📥 Export Logs", use_container_width=True):
            logs = self.system.data_logger.export_logs(format=export_format.lower())
            st.sidebar.download_button(
                label=f"Download {export_format}",
                data=logs,
                file_name=f"system_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{export_format.lower()}",
                mime=f"text/{export_format.lower()}"
            )
        
        # Event Log
        st.sidebar.subheader("📋 Recent Events")
        logs = self.system.data_logger.get_logs(limit=5)
        for log in logs:
            st.sidebar.text(f"🕒 {log['timestamp'].strftime('%H:%M:%S')}")
            st.sidebar.text(f"   {log['message'][:40]}...")
    
    def render_header(self):
        """Render the main header"""
        col1, col2, col3 = st.columns([1, 3, 1])
        with col1:
            st.image(
                "https://cdn-icons-png.flaticon.com/512/3062/3062663.png",
                width=80
            )
        with col2:
            st.title("🚑 Emergency Green Corridor System")
            st.caption(f"{GlobalConfig.SYSTEM_TAGLINE} · {GlobalConfig.SYSTEM_VERSION}")
        with col3:
            # Show live status with zebra alert count
            near_zebra = self.system.system_metrics.ambulances_near_zebra
            if near_zebra > 0:
                st.metric(
                    "🚨 ZEBRA ALERT",
                    f"{near_zebra} ambulances",
                    delta="⚠️ WITHIN 500m!",
                    delta_color="inverse"
                )
            else:
                st.metric(
                    "System Status",
                    "🟢 Online",
                    delta="All clear"
                )
    
    def render_metrics_dashboard(self):
        """Render the metrics dashboard with live statistics"""
        metrics = self.system.system_metrics
        
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        
        with col1:
            st.metric(
                "🚑 Ambulances",
                metrics.total_ambulances,
                delta=f"{metrics.active_ambulances} active"
            )
        with col2:
            st.metric(
                "🟥 Critical",
                metrics.critical_patients,
                delta_color="inverse"
            )
        with col3:
            st.metric(
                "🟧 Severe",
                metrics.severe_patients,
                delta_color="inverse"
            )
        with col4:
            st.metric(
                "🚨 Incidents",
                metrics.active_incidents,
                delta="Active"
            )
        with col5:
            st.metric(
                "⏱️ Avg ETA",
                f"{metrics.average_eta:.1f}s",
                delta="to zebra"
            )
        with col6:
            # ⚡ ZEBRA ALERT METRIC
            near_zebra = metrics.ambulances_near_zebra
            if near_zebra > 0:
                st.metric(
                    "🦓 Near Zebra",
                    f"{near_zebra}",
                    delta="🚨 WITHIN 500m!",
                    delta_color="inverse"
                )
            else:
                st.metric(
                    "🦓 Near Zebra",
                    "0",
                    delta="✅ Clear"
                )
    
    def render_alerts(self):
        """Render the alert section - with ZEBRA CROSSING 500m alerts"""
        # Check for active alerts from the system
        near_zebra_ambulances = []
        for amb in self.system.ambulances:
            for signal in self.system.signals:
                dist = amb.gps.distance_to(signal.gps)
                if dist <= GlobalConfig.CRITICAL_THRESHOLD and amb.condition in [Condition.CRITICAL, Condition.SEVERE]:
                    near_zebra_ambulances.append({
                        "id": amb.id,
                        "condition": amb.condition.value,
                        "distance": dist,
                        "zebra": signal.name
                    })
                    break
        
        if near_zebra_ambulances:
            # Create a prominent alert for each ambulance near zebra
            for alert in near_zebra_ambulances:
                st.markdown(
                    f"""
                    <div class="blink-error">
                        🚨🚨🚨 ZEBRA CROSSING ALERT! 🚨🚨🚨<br>
                        🚑 {alert['id']} is {alert['distance']:.0f}m from {alert['zebra']}<br>
                        ⚡ Condition: {alert['condition']} · CLEAR THE ROAD! ⚡
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                # Also log this as a notification
                self.system.data_logger.log_event(
                    "ZEBRA_ALERT_DISPLAYED",
                    f"Zebra alert: {alert['id']} at {alert['distance']:.0f}m from {alert['zebra']}",
                    alert
                )
        elif self.system.corridor_active:
            st.markdown(
                """
                <div class="blink-error">
                    🚨 CRITICAL EMERGENCY: GREEN CORRIDOR ACTIVATED<br>
                    Ambulance within 500m · CLEAR THE ROAD IMMEDIATELY!
                </div>
                """,
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                """
                <div class="success-box">
                    ✅ All clear · No emergency corridor active<br>
                    All critical ambulances > 500m from zebra crossings
                </div>
                """,
                unsafe_allow_html=True
            )
    
    def render_map(self):
        """Render the interactive map with live positions and ZEBRA CROSSINGS marked"""
        df = self.system.get_dataframe()
        signal_df = self.system.get_signal_dataframe()
        
        if df.empty:
            st.warning("No ambulance data available")
            return
        
        center_lat = df["Latitude"].mean()
        center_lon = df["Longitude"].mean()
        
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=13,
            tiles="OpenStreetMap",
            control_scale=True
        )
        
        # Add signal markers (ZEBRA CROSSINGS)
        for _, row in signal_df.iterrows():
            color = row["State"].lower()
            icon_color = {"green": "green", "yellow": "orange", "red": "red"}.get(color, "gray")
            
            popup_text = f"""
            <b>🦓 {row['Signal_Name']}</b><br>
            <b>ZEBRA CROSSING</b><br>
            State: <b>{row['State']}</b><br>
            Emergency Override: {'🔴 Active' if row['Emergency_Override'] else '⚪ Inactive'}
            """
            
            folium.Marker(
                location=[row["Latitude"], row["Longitude"]],
                popup=folium.Popup(popup_text, max_width=200),
                icon=folium.Icon(color=icon_color, icon="road", prefix="fa")
            ).add_to(m)
            
            # ⚡ Draw 500m radius circle around each zebra crossing
            folium.Circle(
                location=[row["Latitude"], row["Longitude"]],
                radius=500,
                color="red",
                fill=True,
                fillColor="red",
                fillOpacity=0.08,
                weight=2,
                dash_array="5,5",
                popup="⚠️ 500m ZEBRA ALERT ZONE"
            ).add_to(m)
        
        # Add ambulance markers with priority-based sizing
        for _, row in df.iterrows():
            color = {
                "Critical": "red",
                "Severe": "orange",
                "Moderate": "yellow",
                "Stable": "green",
                "Good": "lightgreen"
            }.get(row["Condition"], "blue")
            
            radius = 6 + (row["Priority_Score"] / 20)
            
            # ⚡ Add special indicator if near zebra
            near_zebra = row.get("Near_Zebra", False)
            if near_zebra:
                color = "darkred"
                radius = 12  # Make it bigger
            
            popup_text = f"""
            <b>🚑 {row['Ambulance_ID']}</b><br>
            <b>Condition:</b> {row['Condition']}<br>
            <b>Status:</b> {row['Status']}<br>
            <b>Priority:</b> {row['Priority_Score']:.1f}<br>
            <b>ETA:</b> {row['ETA_Seconds']:.0f}s<br>
            <b>Distance to Zebra:</b> {row['Distance_to_Zebra']:.0f}m<br>
            <b>Nearest Zebra:</b> {row['Nearest_Zebra']}<br>
            {'🦓 <b>WITHIN 500m! ALERT!</b>' if near_zebra else ''}
            <hr>
            <b>❤️ Vitals:</b><br>
            HR: {row['Heart_Rate']} bpm<br>
            BP: {row['BP_Sys']}/{row['BP_Dia']}<br>
            O2: {row['Oxygen_Sat']}%<br>
            Temp: {row['Temperature']:.1f}°C
            """
            
            # Create marker with circle
            folium.CircleMarker(
                location=[row["Latitude"], row["Longitude"]],
                radius=radius,
                popup=folium.Popup(popup_text, max_width=300),
                color=color,
                fill=True,
                fillColor=color,
                fillOpacity=0.8 if near_zebra else 0.7,
                weight=3 if near_zebra else 2,
                tooltip=f"{row['Ambulance_ID']} - {row['Condition']} {'🦓 NEAR ZEBRA!' if near_zebra else ''}"
            ).add_to(m)
            
            # Add trail (last few positions)
            ambulance = self.system.get_ambulance(row["Ambulance_ID"])
            if ambulance and len(ambulance.history) > 1:
                trail_points = [
                    (h["latitude"], h["longitude"])
                    for h in ambulance.history[-5:]
                ]
                folium.PolyLine(
                    trail_points,
                    color=color,
                    weight=2,
                    opacity=0.5,
                    dash_array="5,5"
                ).add_to(m)
        
        folium_static(m, width=800, height=500)
    
    def render_data_table(self):
        """Render the ambulance data table with highlighting"""
        df = self.system.get_dataframe()
        
        if df.empty:
            st.info("No data available")
            return
        
        display_cols = [
            "Ambulance_ID", "Condition", "Status", "Priority_Score",
            "ETA_Seconds", "Distance_to_Zebra", "Heart_Rate",
            "BP_Sys", "BP_Dia", "Oxygen_Sat", "Temperature", "Near_Zebra"
        ]
        display_df = df[display_cols].copy()
        
        display_df["ETA_Seconds"] = display_df["ETA_Seconds"].apply(lambda x: f"{x:.0f}s")
        display_df["Distance_to_Zebra"] = display_df["Distance_to_Zebra"].apply(lambda x: f"{x:.0f}m")
        display_df["Temperature"] = display_df["Temperature"].apply(lambda x: f"{x:.1f}°C")
        display_df["Priority_Score"] = display_df["Priority_Score"].apply(lambda x: f"{x:.1f}")
        display_df["Near_Zebra"] = display_df["Near_Zebra"].apply(lambda x: "🦓 ALERT!" if x else "✅ Safe")
        
        def condition_style(column):
            colors = {
                "Critical": "background-color: #ff4444; color: white",
                "Severe": "background-color: #ff8800; color: white",
                "Moderate": "background-color: #ffcc00; color: black",
                "Stable": "background-color: #44cc44; color: black",
                "Good": "background-color: #00cc88; color: black"
            }
            return [colors.get(val, "") for val in column]
        
        def zebra_style(column):
            return [
                "background-color: #ff0000; color: white; font-weight: bold; animation: blinker 0.6s linear infinite;"
                if "ALERT" in str(val) else ""
                for val in column
            ]
        
        styled_df = (
            display_df.style
            .apply(condition_style, subset=["Condition"])
            .apply(zebra_style, subset=["Near_Zebra"])
        )
        
        st.dataframe(styled_df, use_container_width=True, height=400)
    
    def render_charts(self):
        """Render advanced analytics charts"""
        df = self.system.get_dataframe()
        
        if df.empty:
            st.info("No data for charts")
            return
        
        fig = make_subplots(
            rows=2, cols=3,
            subplot_titles=(
                "Priority Score Distribution",
                "Distance to Zebra",
                "Condition Distribution",
                "Vitals Overview",
                "ETA vs Distance",
                "Status Distribution"
            ),
            specs=[
                [{"type": "bar"}, {"type": "histogram"}, {"type": "domain"}],
                [{"type": "scatter"}, {"type": "scatter"}, {"type": "domain"}]
            ]
        )
        
        # Chart 1: Priority Scores
        fig.add_trace(
            go.Bar(
                x=df["Ambulance_ID"],
                y=df["Priority_Score"],
                name="Priority Score",
                marker_color=df["Priority_Score"].apply(
                    lambda x: "red" if x > 70 else "orange" if x > 40 else "green"
                ),
                text=df["Priority_Score"].apply(lambda x: f"{x:.1f}"),
                textposition="auto"
            ),
            row=1, col=1
        )
        
        # Chart 2: Distance to Zebra Distribution
        fig.add_trace(
            go.Histogram(
                x=df["Distance_to_Zebra"],
                name="Distance to Zebra",
                marker_color="blue",
                nbinsx=20
            ),
            row=1, col=2
        )
        
        # Add vertical line at 500m threshold for histogram subplot
        fig.add_shape(
            type="line",
            x0=500,
            x1=500,
            y0=0,
            y1=1,
            xref="x2",
            yref="paper",
            line=dict(dash="dash", color="red")
        )
        fig.add_annotation(x=500, y=1, text="⚠️ 500m ALERT", row=1, col=2, showarrow=False, font=dict(color="red", size=12))
        
        # Chart 3: Condition Distribution
        condition_counts = df["Condition"].value_counts()
        fig.add_trace(
            go.Pie(
                labels=condition_counts.index,
                values=condition_counts.values,
                name="Conditions",
                hole=0.3
            ),
            row=1, col=3
        )
        
        # Chart 4: Vitals Overview
        fig.add_trace(
            go.Scatter(
                x=df["Ambulance_ID"],
                y=df["Heart_Rate"],
                mode="lines+markers",
                name="Heart Rate",
                line=dict(color="red"),
                marker=dict(size=8)
            ),
            row=2, col=1
        )
        fig.add_trace(
            go.Scatter(
                x=df["Ambulance_ID"],
                y=df["Oxygen_Sat"],
                mode="lines+markers",
                name="Oxygen Saturation",
                line=dict(color="blue"),
                marker=dict(size=8)
            ),
            row=2, col=1
        )
        
        # Chart 5: ETA vs Distance to Zebra
        fig.add_trace(
            go.Scatter(
                x=df["Distance_to_Zebra"],
                y=df["ETA_Seconds"],
                mode="markers",
                name="ETA vs Distance",
                marker=dict(
                    size=10,
                    color=df["Priority_Score"],
                    colorscale="Viridis",
                    showscale=True,
                    colorbar=dict(title="Priority")
                ),
                text=df["Ambulance_ID"],
                hovertemplate="<b>%{text}</b><br>Distance to Zebra: %{x:.0f}m<br>ETA: %{y:.0f}s<br>Priority: %{marker.color:.1f}<extra></extra>"
            ),
            row=2, col=2
        )
        
        # Add vertical line at 500m threshold on ETA chart
        fig.add_shape(
            type="line",
            x0=500,
            x1=500,
            y0=0,
            y1=1,
            xref="x4",
            yref="paper",
            line=dict(dash="dash", color="red")
        )
        
        # Chart 6: Status Distribution
        status_counts = df["Status"].value_counts()
        fig.add_trace(
            go.Pie(
                labels=status_counts.index,
                values=status_counts.values,
                name="Status",
                hole=0.3
            ),
            row=2, col=3
        )
        
        fig.update_layout(
            height=700,
            showlegend=True,
            title_text="Live System Analytics - 🦓 Zebra Crossing Alerts",
            title_font_size=20
        )
        
        fig.update_xaxes(title_text="Ambulance", row=1, col=1)
        fig.update_yaxes(title_text="Priority Score", row=1, col=1)
        fig.update_xaxes(title_text="Distance to Zebra (m)", row=1, col=2)
        fig.update_yaxes(title_text="Frequency", row=1, col=2)
        fig.update_xaxes(title_text="Ambulance", row=2, col=1)
        fig.update_yaxes(title_text="Value", row=2, col=1)
        fig.update_xaxes(title_text="Distance to Zebra (m)", row=2, col=2)
        fig.update_yaxes(title_text="ETA (s)", row=2, col=2)
        
        st.plotly_chart(fig, use_container_width=True)
    
    def render_vitals_dashboard(self):
        """Render patient vitals dashboard"""
        df = self.system.get_dataframe()
        
        if df.empty:
            st.info("No vitals data available")
            return
        
        st.subheader("❤️ Patient Vitals Monitor")
        
        selected_amb = st.selectbox(
            "Select Ambulance for Detailed Vitals",
            df["Ambulance_ID"].tolist()
        )
        
        amb_data = df[df["Ambulance_ID"] == selected_amb].iloc[0]
        
        # Show if near zebra
        if amb_data["Near_Zebra"]:
            st.warning(f"🦓 {selected_amb} is WITHIN 500m of a ZEBRA CROSSING! ALERT! 🚨")
        
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        
        with col1:
            hr = amb_data["Heart_Rate"]
            color = "green" if 55 <= hr <= 120 else "red"
            st.metric(
                "Heart Rate",
                f"{hr} bpm",
                delta="Normal" if 55 <= hr <= 120 else "⚠️ Abnormal",
                delta_color="off" if 55 <= hr <= 120 else "inverse"
            )
        
        with col2:
            bp = f"{amb_data['BP_Sys']}/{amb_data['BP_Dia']}"
            st.metric("Blood Pressure", bp)
        
        with col3:
            ox = amb_data["Oxygen_Sat"]
            st.metric(
                "O₂ Saturation",
                f"{ox}%",
                delta="Normal" if ox >= 90 else "⚠️ Low"
            )
        
        with col4:
            temp = amb_data["Temperature"]
            st.metric(
                "Temperature",
                f"{temp:.1f}°C",
                delta="Normal" if 36.0 <= temp <= 38.0 else "⚠️ Abnormal"
            )
        
        with col5:
            resp = amb_data["Resp_Rate"]
            st.metric(
                "Respiration",
                f"{resp} bpm",
                delta="Normal" if 10 <= resp <= 22 else "⚠️ Abnormal"
            )
        
        with col6:
            pain = amb_data["Pain_Level"]
            st.metric(
                "Pain Level",
                f"{pain}/10",
                delta="High" if pain >= 7 else "Low"
            )
        
        ambulance = self.system.get_ambulance(selected_amb)
        if ambulance:
            anomalies = self.system.anomaly_detector.detect_anomalies(ambulance.vitals)
            if anomalies:
                st.warning(f"⚠️ {len(anomalies)} anomalies detected")
                for anomaly in anomalies:
                    st.write(f"• {anomaly['message']} ({anomaly['severity']})")
            else:
                st.success("✅ No anomalies detected")
    
    def render_incident_management(self):
        """Render incident management dashboard"""
        df = self.system.get_incident_dataframe()
        
        st.subheader("🚨 Incident Management")
        
        if df.empty:
            st.info("No incidents reported")
            return
        
        col1, col2 = st.columns(2)
        with col1:
            active = df[df["Status"] == "Active"]
            st.metric("Active Incidents", len(active))
        with col2:
            resolved = df[df["Status"] == "Resolved"]
            st.metric("Resolved Incidents", len(resolved))
        
        st.dataframe(df, use_container_width=True)
    
    def render_signal_status(self):
        """Render traffic signal status - ZEBRA CROSSINGS"""
        signal_df = self.system.get_signal_dataframe()
        
        st.subheader("🦓 ZEBRA CROSSING STATUS")
        
        cols = st.columns(len(signal_df))
        for idx, (_, row) in enumerate(signal_df.iterrows()):
            with cols[idx]:
                color = row["State"].lower()
                emoji = {"green": "🟢", "yellow": "🟡", "red": "🔴"}.get(color, "⚪")
                st.markdown(f"**{row['Signal_Name']}**")
                st.markdown(f"{emoji} **{row['State']}**")
                if row['Emergency_Override']:
                    st.warning("🔴 Emergency Override")
                if row['Is_Zebra']:
                    st.caption("🦓 Zebra Crossing")
    
    def render_route_optimization(self):
        """Render route optimization dashboard"""
        st.subheader("🗺️ Route Optimization")
        
        ambulance_ids = [amb.id for amb in self.system.ambulances]
        selected_amb = st.selectbox("Select Ambulance", ambulance_ids, key="route_amb")
        
        ambulance = self.system.get_ambulance(selected_amb)
        if ambulance and self.system.signals:
            nearest_signal = min(
                self.system.signals,
                key=lambda s: ambulance.gps.distance_to(s.gps)
            )
            
            route = self.system.route_optimizer.optimize_route(
                ambulance.gps,
                nearest_signal.gps,
                self.system.signals,
                "Clear",
                ambulance.congestion_factor
            )
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric(
                    "📏 Distance to Zebra",
                    f"{route['distance_meters']:.0f}m"
                )
            with col2:
                st.metric(
                    "⏱️ ETA",
                    f"{route['estimated_duration_seconds']:.0f}s"
                )
            with col3:
                in_zone = route['distance_meters'] <= GlobalConfig.CRITICAL_THRESHOLD
                st.metric(
                    "🦓 In Alert Zone",
                    "⚠️ YES" if in_zone else "✅ No",
                    delta="500m threshold"
                )
            
            if route['optimal_signal']:
                st.info(f"🚦 Optimal signal: {route['optimal_signal']}")

# ============================================================
# SECTION 8: MAIN APPLICATION
# ============================================================

def main():
    """Main application entry point - AUTO-RUN SIMULATION WITH ZEBRA ALERTS"""
    
    # Initialize system
    system = EmergencyCorridorSystem()
    system.initialize_system()
    
    # Initialize UI renderer
    ui = UIRenderer(system)
    
    # ---- PAGE CONFIG ----
    st.set_page_config(
        page_title="🚑 Emergency Green Corridor System",
        page_icon="🚨",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # ---- CUSTOM CSS ----
    st.markdown("""
    <style>
        .blink-error {
            animation: blinker 0.5s linear infinite;
            background: linear-gradient(135deg, #ff0000, #cc0000);
            color: white !important;
            padding: 25px;
            border-radius: 12px;
            font-size: 28px;
            font-weight: bold;
            text-align: center;
            margin: 20px 0;
            box-shadow: 0 4px 20px rgba(255,0,0,0.5);
            border: 3px solid #ff4444;
        }
        @keyframes blinker {
            0% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.5; transform: scale(1.02); }
            100% { opacity: 1; transform: scale(1); }
        }
        .success-box {
            background: linear-gradient(135deg, #00c853, #00e676);
            color: white !important;
            padding: 25px;
            border-radius: 12px;
            font-size: 28px;
            font-weight: bold;
            text-align: center;
            margin: 20px 0;
            box-shadow: 0 4px 15px rgba(0,200,80,0.3);
        }
        .metric-card {
            background: linear-gradient(135deg, #f5f5f5, #e8e8e8);
            padding: 15px;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .stButton > button {
            width: 100%;
            border-radius: 8px;
            font-weight: bold;
        }
        .stSidebar {
            background: linear-gradient(180deg, #1a1a2e, #16213e);
        }
        .stDataFrame {
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1, h2, h3 {
            font-weight: 700 !important;
        }
        .vital-normal { color: #00c853; }
        .vital-warning { color: #ffa000; }
        .vital-danger { color: #d32f2f; }
        .zebra-alert {
            background: #ff0000;
            color: white;
            padding: 5px 10px;
            border-radius: 20px;
            font-weight: bold;
            animation: blinker 0.8s linear infinite;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # ---- SIDEBAR ----
    ui.render_sidebar()
    
    # ---- MAIN CONTENT ----
    ui.render_header()
    st.divider()
    
    # ⚡ AUTO-RUN SIMULATION - RUNS EVERY TICK
    # Get simulation state from session
    sim_running = st.session_state.get("sim_running", True)
    sim_speed = st.session_state.get("sim_speed", 3)
    
    if sim_running:
        # Run multiple ticks based on speed
        ticks_to_run = sim_speed
        for _ in range(ticks_to_run):
            system.run_simulation_tick(0.3)  # Fast tick for smooth movement
    else:
        # Still run a tick occasionally to keep things fresh
        system.run_simulation_tick(1.0)
    
    # ---- METRICS ----
    ui.render_metrics_dashboard()
    st.divider()
    
    # ---- ALERTS ----
    ui.render_alerts()
    st.divider()
    
    # ---- MAP AND DATA ----
    col1, col2 = st.columns([2, 1])
    with col1:
        ui.render_map()
    with col2:
        ui.render_data_table()
    st.divider()
    
    # ---- SIGNAL STATUS ----
    ui.render_signal_status()
    st.divider()
    
    # ---- VITALS ----
    ui.render_vitals_dashboard()
    st.divider()
    
    # ---- CHARTS ----
    ui.render_charts()
    st.divider()
    
    # ---- INCIDENT MANAGEMENT ----
    col1, col2 = st.columns(2)
    with col1:
        ui.render_incident_management()
    with col2:
        ui.render_route_optimization()
    st.divider()
    
    # ---- FOOTER ----
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        near_zebra = system.system_metrics.ambulances_near_zebra
        alert_text = f"🦓 {near_zebra} ambulances within 500m of ZEBRA CROSSING!" if near_zebra > 0 else "🦓 All ambulances > 500m from zebra crossings"
        
        st.caption(f"""
        🏥 {GlobalConfig.COMPANY_NAME}  
        📅 {datetime.now().strftime('%A, %B %d, %Y - %H:%M:%S')}  
        🔄 System Uptime: {(datetime.now() - system.performance_monitor.start_time).total_seconds() / 3600:.1f} hours  
        📊 Total Ticks: {system.tick_count}  
        🚑 Fleet: {len(system.ambulances)} ambulances | 🦓 {len(system.signals)} zebra crossings
        {alert_text}
        """)
    
    st.caption(f"🚀 {GlobalConfig.SYSTEM_NAME} · Version {GlobalConfig.SYSTEM_VERSION} · ⚡ AUTO-RUN SIMULATION ACTIVE")

# ============================================================
# SECTION 9: APPLICATION ENTRY POINT
# ============================================================

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        st.error(f"🚨 System Error: {str(e)}")
        st.info("Please check system logs for details. If problem persists, restart the application.")
        raise

