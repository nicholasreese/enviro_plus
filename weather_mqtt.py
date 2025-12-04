import paho.mqtt.client as mqtt
import time
import json
from datetime import datetime
import logging
import time

from bme280 import BME280
from smbus2 import SMBus

bus = SMBus(1)
bme280 = BME280(i2c_dev=bus)

# MQTT Configuration
MQTT_BROKER = "100.74.179.13"
MQTT_PORT = 1883
MQTT_KEEPALIVE = 60
MQTT_CLIENT_ID = "bme280_sensor_client"

# Topic definitions
TOPIC_TEMPERATURE = "sensors/temperature"
TOPIC_PRESSURE = "sensors/pressure"
TOPIC_HUMIDITY = "sensors/humidity"

# Connection timeout and retry settings
CONNECTION_TIMEOUT = 10
MAX_RECONNECT_DELAY = 60
RECONNECT_RATE = 5

def on_connect(client, userdata, flags, rc):
    """Callback for when the client receives a CONNACK response from the server."""
    if rc == 0:
        print(f"Connected to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}")
    else:
        print(f"Failed to connect, return code {rc}")

def on_disconnect(client, userdata, rc):
    """Callback for when the client disconnects from the server."""
    if rc != 0:
        print(f"Unexpected disconnection. RC: {rc}")

def on_publish(client, userdata, mid):
    """Callback for when a message is published."""
    print(f"Message {mid} published successfully")

def create_mqtt_client():
    """Create and configure MQTT client."""
    client = mqtt.Client(client_id=MQTT_CLIENT_ID, clean_session=True)
    
    # Assign callback functions
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_publish = on_publish
    
    # Optional: Set username and password if your broker requires authentication
    # client.username_pw_set(username="your_username", password="your_password")
    
    return client

def connect_mqtt(client):
    """Connect to MQTT broker with retry logic."""
    retry_count = 0
    while True:
        try:
            print(f"Attempting to connect to MQTT broker at {MQTT_BROKER}:{MQTT_PORT}...")
            client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
            client.loop_start()  # Start the background thread for network operations
            
            # Wait for connection to be established
            timeout = time.time() + CONNECTION_TIMEOUT
            while not client.is_connected() and time.time() < timeout:
                time.sleep(0.1)
            
            if client.is_connected():
                return True
            else:
                print("Connection timeout")
                
        except Exception as e:
            print(f"Connection failed: {e}")
        
        retry_count += 1
        wait_time = min(retry_count * RECONNECT_RATE, MAX_RECONNECT_DELAY)
        print(f"Retrying in {wait_time} seconds...")
        time.sleep(wait_time)

def publish_sensor_data(client, temperature, pressure, humidity):
    """Publish sensor data to MQTT topics."""
    try:
        # Create payload with timestamp for better tracking
        timestamp = datetime.now().isoformat()
        
        # Publish temperature
        temp_payload = json.dumps({
            "value": temperature,
            "unit": "°C",
            "timestamp": timestamp
        })
        result = client.publish(TOPIC_TEMPERATURE, temp_payload, qos=1, retain=True)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            print(f"Failed to publish temperature: {result.rc}")
        else:
            print(f"Temperature published: {temperature}°C")
        
        # Publish pressure
        pressure_payload = json.dumps({
            "value": pressure,
            "unit": "hPa",
            "timestamp": timestamp
        })
        result = client.publish(TOPIC_PRESSURE, pressure_payload, qos=1, retain=True)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            print(f"Failed to publish pressure: {result.rc}")
        else:
            print(f"Pressure published: {pressure} hPa")
        
        # Publish humidity
        humidity_payload = json.dumps({
            "value": humidity,
            "unit": "%",
            "timestamp": timestamp
        })
        result = client.publish(TOPIC_HUMIDITY, humidity_payload, qos=1, retain=True)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            print(f"Failed to publish humidity: {result.rc}")
        else:
            print(f"Humidity published: {humidity}%")
            
        return True
        
    except Exception as e:
        print(f"Error publishing data: {e}")
        return False

def main():
    """Main function to read sensors and publish data."""
    
    # Create MQTT client
    client = create_mqtt_client()
    
    # Connect to broker
    if not connect_mqtt(client):
        print("Failed to connect to MQTT broker")
        return
    
    try:
        while True:
            temperature = round(bme280.get_temperature(), 1)
            pressure = round(bme280.get_pressure(), 1)
            humidity = round(bme280.get_humidity(), 1)
            
            # For testing purposes (replace with actual readings):
            # temperature = 22.5  # Replace with actual temperature reading
            # pressure = 1013.25  # Replace with actual pressure reading
            # humidity = 45.2     # Replace with actual humidity reading
            
            # Check if client is still connected
            if not client.is_connected():
                print("Lost connection, attempting to reconnect...")
                client.loop_stop()
                if not connect_mqtt(client):
                    continue
            
            # Publish sensor data
            success = publish_sensor_data(client, temperature, pressure, humidity)
            
            if success:
                print(f"Sensor data published at {datetime.now()}")
            
            # Wait before next reading (adjust interval as needed)
            time.sleep(60)  # Publish every 60 seconds
            
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Unexpected error: {e}")
    finally:
        client.loop_stop()
        client.disconnect()
        print("Disconnected from MQTT broker")

# Simplified version if you just want to send once
def send_single_reading(temperature, pressure, humidity):
    """Send a single reading to MQTT broker."""
    client = create_mqtt_client()
    
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, MQTT_KEEPALIVE)
        client.loop_start()
        
        # Wait for connection
        time.sleep(1)
        
        if client.is_connected():
            publish_sensor_data(client, temperature, pressure, humidity)
        else:
            print("Failed to connect to broker")
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()