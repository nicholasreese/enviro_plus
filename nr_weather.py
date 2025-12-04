#!/usr/bin/env python3

import logging
import time

from bme280 import BME280
from smbus2 import SMBus

bus = SMBus(1)
bme280 = BME280(i2c_dev=bus)

while True:
    temperature = round(bme280.get_temperature(), 1)
    pressure = round(bme280.get_pressure(), 1)
    humidity = round(bme280.get_humidity(), 1)
    print(temperature)
    print(pressure)
    print(humidity)
    print("-----")
    
    time.sleep(3)