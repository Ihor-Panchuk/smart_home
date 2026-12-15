import psycopg
from dotenv import load_dotenv
import os
from contextlib import contextmanager

load_dotenv()


@contextmanager
def database_connection():
    connection = get_connection()

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_connection():
    database_url = os.getenv("DATABASE_URL")

    if database_url is None:
        raise ValueError("DATABASE_URL is not set")

    connection = psycopg.connect(database_url)
    return connection


keys = ["id", "name", "device_type", "is_on",
        "brightness", "temperature", "is_locked", "user_id"]


def devices_to_dict(devices):
    result = []
    for device in devices:
        dct = dict(zip(keys, device))
        result.append(dct)
    return result


def device_to_dict(device):
    return dict(zip(keys, device))


def get_devices(user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM devices WHERE user_id = %s", (user_id,))
            devices = cursor.fetchall()

    return devices_to_dict(devices)


def get_device(device_id, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM devices WHERE id = %s AND user_id = %s", (device_id, user_id))
            device = cursor.fetchone()
    if device is None:
        return None
    return device_to_dict(device)


def get_devices_by_type(device_type, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM devices WHERE device_type = %s AND user_id = %s", (device_type, user_id))
            devices = cursor.fetchall()
    return devices_to_dict(devices)


def get_devices_by_status(is_on, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM devices WHERE is_on = %s AND user_id = %s", (is_on, user_id))
            devices = cursor.fetchall()
    return devices_to_dict(devices)


def add_device(name, device_type, is_on, brightness, temperature, is_locked, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("INSERT INTO devices (name, device_type, is_on, brightness, temperature, is_locked, user_id) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id, name, device_type, is_on, brightness, temperature, is_locked, user_id",
                           (name, device_type, is_on, brightness, temperature, is_locked, user_id))
            device = cursor.fetchone()
    return device_to_dict(device)


def delete_device(device_id, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM devices WHERE id = %s AND user_id = %s RETURNING id, name, device_type, is_on, brightness, temperature, is_locked, user_id", (device_id, user_id))
            device = cursor.fetchone()
    if device is None:
        return None
    return device_to_dict(device)


def update_device_name(device_id, new_name, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("UPDATE devices SET name = %s WHERE id = %s AND user_id = %s RETURNING id, name, device_type, is_on, brightness, temperature, is_locked, user_id",
                           (new_name, device_id, user_id))
            device = cursor.fetchone()
    if device is None:
        return None
    return device_to_dict(device)


def turn_on_device(device_id, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE devices SET is_on = TRUE WHERE id = %s AND user_id = %s  RETURNING id, name, device_type, is_on, brightness, temperature, is_locked, user_id", (device_id, user_id))
            device = cursor.fetchone()
    if device is None:
        return None
    return device_to_dict(device)


def turn_off_device(device_id, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE devices SET is_on = FALSE WHERE id = %s AND user_id = %s  RETURNING id, name, device_type, is_on, brightness, temperature, is_locked, user_id", (device_id, user_id))
            device = cursor.fetchone()
    if device is None:
        return None
    return device_to_dict(device)


def update_brightness(device_id, brightness, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE devices SET brightness = %s WHERE id = %s AND user_id = %s RETURNING id, name, device_type, is_on, brightness, temperature, is_locked, user_id", (brightness, device_id, user_id))
            device = cursor.fetchone()
    if device is None:
        return None
    return device_to_dict(device)


def update_temperature(device_id, temperature, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE devices SET temperature = %s WHERE id = %s AND user_id = %s RETURNING id, name, device_type, is_on, brightness, temperature, is_locked, user_id", (temperature, device_id, user_id))
            device = cursor.fetchone()
    if device is None:
        return None
    return device_to_dict(device)


def lock_device(device_id, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE devices SET is_locked = TRUE WHERE id = %s AND user_id = %s RETURNING id, name, device_type, is_on, brightness, temperature, is_locked, user_id", (device_id, user_id))
            device = cursor.fetchone()
    if device is None:
        return None
    return device_to_dict(device)


def unlock_device(device_id, user_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE devices SET is_locked = FALSE WHERE id = %s AND user_id = %s RETURNING id, name, device_type, is_on, brightness, temperature, is_locked, user_id", (device_id, user_id))
            device = cursor.fetchone()
    if device is None:
        return None
    return device_to_dict(device)


def create_user(username, password_hash):
    try:
        with database_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                    (username, password_hash)
                )
        return True

    except psycopg.errors.UniqueViolation:
        return False


def get_user_by_username(username):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT * FROM users WHERE username = %s", (username,))
            user = cursor.fetchone()
    if user is None:
        return None
    return user
