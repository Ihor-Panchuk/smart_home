from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field, field_validator
import database
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pwdlib import PasswordHash
import os
import jwt
import httpx
from datetime import datetime, timedelta, timezone
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

oauth2_scheme = HTTPBearer()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"


def create_access_token(user_id, username):
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    payload = {
        "sub": username,
        "user_id": user_id,
        "exp": expires
    }

    token = jwt.encode(payload, JWT_SECRET_KEY, algorithm=ALGORITHM)

    return token


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(oauth2_scheme)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[ALGORITHM])
        if "sub" not in payload or "user_id" not in payload:
            raise HTTPException(
                status_code=401, detail="Invalid token")
        if type(payload["user_id"]) is not int:
            raise HTTPException(
                status_code=401, detail="Invalid token")
        if not isinstance(payload["sub"], str) or not payload["sub"].strip():
            raise HTTPException(
                status_code=401, detail="Invalid token")
        return {
            "username": payload["sub"],
            "user_id": payload["user_id"]
        }

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )


password_hash = PasswordHash.recommended()


class DeviceData(BaseModel):
    name: str = Field(min_length=1)
    device_type: str
    brightness: int | None = Field(default=None, ge=0, le=100)
    temperature: int | None = Field(default=None, ge=10, le=30)
    is_on: bool = False
    is_locked: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Device name cannot be empty!")
        return value


class UserData(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Username cannot be empty!")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        value = value.strip()
        if not value:
            raise ValueError(
                "Password cannot be empty or contain only whitespace!")
        return value


class LoginData(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Username cannot be empty!")
        return value


class NameData(BaseModel):
    name: str


class BrightnessData(BaseModel):
    brightness: int = Field(ge=0, le=100)


class TemperatureData(BaseModel):
    temperature: int = Field(ge=10, le=30)


class SensorData(BaseModel):
    temperature: float
    humidity: float


app = FastAPI()

ESP32_URL = "http://172.20.10.2"


def control_physical_light(action: str):
    url = f"{ESP32_URL}/light/{action}"

    response = httpx.get(url, timeout=3)
    response.raise_for_status()

    return response.text


def control_physical_brightness(value: int):
    response = httpx.get(
        f"{ESP32_URL}/light/brightness",
        params={"value": value},
        timeout=3
    )
    response.raise_for_status()

    return response.text


latest_sensor_data = None


@app.post("/sensor-data")
def receive_sensor_data(data: SensorData):
    global latest_sensor_data

    latest_sensor_data = data

    return {
        "message": "Sensor data received",
        "temperature": data.temperature,
        "humidity": data.humidity
    }


@app.get("/sensor-data")
def get_sensor_data():
    return latest_sensor_data


@app.get("/")
def home():
    return RedirectResponse("/frontend/index.html")


app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")


@app.get("/devices")
def get_devices(current_user=Depends(get_current_user)):
    return database.get_devices(current_user["user_id"])


@app.get("/devices/{device_id}")
def get_device(device_id: int, current_user=Depends(get_current_user)):
    device = database.get_device(device_id, current_user["user_id"])
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@app.get("/devices/type/{device_type}")
def get_device_by_type(device_type: str, current_user=Depends(get_current_user)):
    devices = database.get_devices_by_type(
        device_type, current_user["user_id"])
    return devices


@app.get("/devices/is_on/{is_on}")
def get_devices_by_status(is_on: bool, current_user=Depends(get_current_user)):
    devices = database.get_devices_by_status(is_on, current_user["user_id"])
    return devices


@app.get("/devices/{device_id}/status")
def device_status(device_id: int, current_user=Depends(get_current_user)):
    device = database.get_device(device_id, current_user["user_id"])
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    if device["device_type"] == "light":
        status = {"id": device["id"],
                  "is_on": device["is_on"],
                  "brightness": device["brightness"]}
        return status
    elif device["device_type"] == "thermostat":
        status = {"id": device["id"],
                  "is_on": device["is_on"],
                  "temperature": device["temperature"]}
        return status
    elif device["device_type"] == "door_lock":
        status = {"id": device["id"],
                  "is_locked": device["is_locked"]}
        return status
    else:
        raise HTTPException(
            status_code=400, detail="Unknown device type")


# delete devices


@app.delete("/devices/{device_id}")
def del_device(device_id: int, current_user=Depends(get_current_user)):
    device = database.delete_device(device_id, current_user["user_id"])
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return device

# add a device


@app.post("/devices")
def add_device(data: DeviceData, current_user=Depends(get_current_user)):
    if data.device_type not in ["light", "thermostat", "door_lock"]:
        raise HTTPException(
            status_code=400, detail="The specified device type is not supported"
        )
    if data.device_type == "light" and data.temperature is not None:
        raise HTTPException(
            status_code=400, detail="Light devices do not support the temperature parameter")

    if data.device_type == "thermostat" and data.brightness is not None:
        raise HTTPException(
            status_code=400, detail="Thermostat devices do not support the brightness parameter")

    if data.device_type == "door_lock" and data.temperature is not None:
        raise HTTPException(
            status_code=400, detail="Door lock devices do not support the temperature parameter")

    if data.device_type == "door_lock" and data.brightness is not None:
        raise HTTPException(
            status_code=400, detail="Door lock devices do not support the brightness parameter")

    if data.device_type != "door_lock" and data.is_locked is not None:
        raise HTTPException(
            status_code=400, detail="The is_locked parameter is only supported for door lock devices")
    device = database.add_device(
        data.name, data.device_type, data.is_on, data.brightness, data.temperature, data.is_locked, current_user["user_id"])
    return device

# update a device


@app.put("/devices/{device_id}")
def change_device(device_id: int, data: NameData, current_user=Depends(get_current_user)):
    device = database.update_device_name(
        device_id, data.name, current_user["user_id"])
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return device

# turn a device on or off


@app.put("/devices/{device_id}/on")
def turn_on(device_id: int, current_user=Depends(get_current_user)):
    device = database.get_device(device_id, current_user["user_id"])
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    if device["device_type"] == "light":
        try:
            control_physical_light("on")
        except httpx.HTTPError:
            raise HTTPException(
                status_code=503,
                detail="Physical light controller is unavailable"
            )
    device = database.turn_on_device(
        device_id, current_user["user_id"]
    )
    return device


@app.put("/devices/{device_id}/off")
def turn_off(device_id: int, current_user=Depends(get_current_user)):
    device = database.get_device(device_id, current_user["user_id"])

    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")

    if device["device_type"] == "light":
        try:
            control_physical_light("off")
        except httpx.HTTPError:
            raise HTTPException(
                status_code=503,
                detail="Physical light controller is unavailable"
            )
    device = database.turn_off_device(
        device_id, current_user["user_id"]
    )
    return device
# ==============================================================================

# manage device settings
# brightness


@app.put("/devices/{device_id}/brightness")
def change_brightness(device_id: int, data: BrightnessData, current_user=Depends(get_current_user)):
    device = database.get_device(device_id, current_user["user_id"])
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    if device["device_type"] != "light":
        raise HTTPException(
            status_code=400, detail="The brightness parameter is only supported for light devices")
    try:
        control_physical_brightness(data.brightness)
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="Physical light controller is unavailable")

    result = database.update_brightness(
        device_id, data.brightness, current_user["user_id"])

    return result


# temperature
@app.put("/devices/{device_id}/temperature")
def change_temperature(device_id: int, data: TemperatureData, current_user=Depends(get_current_user)):
    device = database.get_device(device_id, current_user["user_id"])
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    if device["device_type"] != "thermostat":
        raise HTTPException(
            status_code=400, detail="The temperature parameter is only supported for thermostat devices")
    result = database.update_temperature(
        device_id, data.temperature, current_user["user_id"])
    return result
# ==============================================================================

# endpoints for changing the DoorLock state
# endpoint for locking the door


@app.put("/devices/{device_id}/lock")
def lock(device_id: int, current_user=Depends(get_current_user)):
    device = database.get_device(device_id, current_user["user_id"])
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    if device["device_type"] != "door_lock":
        raise HTTPException(
            status_code=400, detail="The is_locked parameter is only supported for door lock devices")
    result = database.lock_device(device_id, current_user["user_id"])
    return result

# endpoint for unlocking the door


@app.put("/devices/{device_id}/unlock")
def unlock(device_id: int, current_user=Depends(get_current_user)):
    device = database.get_device(device_id, current_user["user_id"])
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    if device["device_type"] != "door_lock":
        raise HTTPException(
            status_code=400, detail="The is_locked parameter is only supported for door lock devices")
    result = database.unlock_device(device_id, current_user["user_id"])
    return result
# ==============================================================================

# endpoint for user registration


@app.post("/register")
def register(user: UserData):
    hashed_password = password_hash.hash(user.password)
    created = database.create_user(user.username, hashed_password)
    if not created:
        raise HTTPException(
            status_code=400, detail="A user with this username already exists")

    return {"message": "User created successfully"}

# endpoint for user login
# validate username and password


@app.post("/login")
def login(user: LoginData):
    db_user = database.get_user_by_username(user.username)
    if db_user is None:
        raise HTTPException(
            status_code=401, detail="Invalid username or password")
    if not password_hash.verify(user.password, db_user[2]):
        raise HTTPException(
            status_code=401, detail="Invalid username or password")
    token = create_access_token(db_user[0], db_user[1])

    return {
        "message": "Login successful",
        "access_token": token
    }

# ==============================================================================


@app.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return {"username": current_user["username"]}
