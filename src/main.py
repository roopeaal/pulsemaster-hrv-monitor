from piotimer import Piotimer as Timer
from ssd1306 import SSD1306_I2C
from machine import Pin, ADC, I2C, PWM
from fifo import Fifo
import utime
import array

# GPIO PINS
adc = ADC(26)
i2c = I2C(1, scl=Pin(15), sda=Pin(14))
oled = SSD1306_I2C(128, 64, i2c)
led_onboard = Pin("LED", Pin.OUT)
led21 = PWM(Pin(21))
led21.freq(1000)
rot_push = Pin(12, mode=Pin.IN, pull=Pin.PULL_UP)
rot_a = Pin(10, mode=Pin.IN, pull=Pin.PULL_UP)
rot_b = Pin(11, mode=Pin.PULL_UP)

# Variables
samplerate = 250
samples = Fifo(32)
mode = 0
current_option = 0
pressed_once = False
menu_options = ["Measure HR", "HRV Analysis"]
menu_length = len(menu_options)
brightness = 0  # Initialize brightness

# HRV Calculation Functions
def meanPPI_calculator(data):
    return round(sum(data) / len(data))

def meanHR_calculator(meanPPI):
    return round(60 * 1000 / meanPPI)

def SDNN_calculator(data, PPI):
    return round((sum((i - PPI) ** 2 for i in data) / (len(data) - 1)) ** 0.5)

def RMSSD_calculator(data):
    return round((sum((data[i + 1] - data[i]) ** 2 for i in range(len(data) - 1)) / (len(data) - 1)) ** 0.5)

def calculate_metrics(PPI_array):
    mean_ppi = meanPPI_calculator(PPI_array)
    mean_hr = meanHR_calculator(mean_ppi)
    rmssd = RMSSD_calculator(PPI_array)
    sdnn = SDNN_calculator(PPI_array, mean_ppi)
    return mean_hr, mean_ppi, rmssd, sdnn

# Function to read ADC
def read_adc(tid):
    x = adc.read_u16()
    samples.put(x)

# Function to display welcome message
def welcome_text():
    oled.fill(0)
    oled.text("Welcome to", 26, 17, 1)
    oled.text("Pulsemaster", 22, 27, 1)
    oled.show()
    utime.sleep_ms(3750)

# Function to display menu options
def display_menu():
    oled.fill(0)
    for i in range(menu_length):
        if i == current_option:
            oled.text(">", 0, i * 10 + 20, 1)
        oled.text(f"{i + 1}. {menu_options[i]}", 8, i * 10 + 20, 1)
    oled.show()

# Rotary encoder interrupt handler
def encoder_interrupt(pin):
    global current_option
    if mode == 0:
        if rot_a.value() != rot_b.value():
            current_option = (current_option + 1) % menu_length
        else:
            current_option = (current_option - 1) % menu_length
        display_menu()

# Button interrupt handler
DEBOUNCE_DELAY = 200
last_change_time = utime.ticks_ms()

def button_interrupt(pin):
    global mode, last_change_time, pressed_once
    current_time = utime.ticks_ms()
    current_state = rot_push.value()

    if current_time - last_change_time > DEBOUNCE_DELAY and not current_state and not pressed_once:
        pressed_once = True
        if mode == 0:
            mode = current_option + 1
            led_onboard.value(1)
            utime.sleep(0.15)
            led_onboard.value(0)
        last_change_time = current_time
    elif current_state:
        pressed_once = False

def wait_for_start_message():
    oled.fill(0)
    lines = [
        "Start",
        "measurement",
        "by pressing",
        "the button"
    ]
    oled_width = 128
    for i, line in enumerate(lines):
        text_width = len(line) * 8
        x = (oled_width - text_width) // 2
        y = 10 + i * 10
        oled.text(line, x, y, 1)
    oled.show()

    while rot_push.value():
        utime.sleep(0.1)

def measure_hr():
    global mode, last_display_time
    last_display_time = utime.ticks_ms()  # Initialize `last_display_time`

    oled.fill(0)
    oled.text("Measuring...", 20, 20, 1)
    oled.show()
    utime.sleep(2)

    avg_size = 128
    buffer = [0] * avg_size

    disp_div = samplerate // 25
    disp_count = 0
    capture_length = samplerate * 60

    index = 0
    capture_count = 0
    subtract_old_sample = False
    sample_sum = 0

    min_bpm = 30
    max_bpm = 240
    sample_peak = 0
    sample_index = 0
    previous_peak = 0
    previous_index = 0
    PPI_array = []

    tmr = Timer(freq=samplerate, callback=read_adc)

    while capture_count < capture_length and mode == 1:
        if not samples.empty():
            x = samples.get()
            disp_count += 1

            if disp_count >= disp_div:
                disp_count = 0
                current_time = utime.ticks_ms()
                if utime.ticks_diff(current_time, last_display_time) >= 5000:
                    oled.fill(0)
                    if len(PPI_array) > 0:
                        mean_PPI = sum(PPI_array) / len(PPI_array)
                        bpm = int(60 * 1000 / mean_PPI)
                        if min_bpm <= bpm <= max_bpm:
                            text = f"{bpm} BPM"
                            text_length = len(text) * 8
                            text_x = (oled.width - text_length) // 2
                            oled.text(text, text_x, 20, 1)

                            message1 = "Press the button"
                            message2 = "to stop"
                            message1_length = len(message1) * 8
                            message2_length = len(message2) * 8
                            message1_x = (oled.width - message1_length) // 2
                            message2_x = (oled.width - message2_length) // 2
                            message_y = 42

                            oled.text(message1, message1_x, message_y, 1)
                            oled.text(message2, message2_x, message_y + 8, 1)

                            oled.show()

                    last_display_time = current_time

            buffer[index] = x
            capture_count += 1
            index += 1
            if index >= avg_size:
                index = 0
                subtract_old_sample = True

            if subtract_old_sample:
                old_sample = buffer[index]
            else:
                old_sample = 0
            sample_sum = sample_sum + x - old_sample

            sample_avg = sample_sum / avg_size if subtract_old_sample else 0
            if x > sample_avg * 1.05:
                if x > sample_peak:
                    sample_peak = x
                    sample_index = capture_count
            else:
                if sample_peak > 0 and (sample_index - previous_index) > (60 * samplerate / max_bpm):
                    interval = sample_index - previous_index
                    interval_ms = int(interval * 1000 / samplerate)
                    PPI_array.append(interval_ms)
                    previous_peak = sample_peak
                    previous_index = sample_index
                sample_peak = 0

        if not rot_push.value():
            mode = 0
            led_onboard.value(1)
            utime.sleep(0.15)
            led_onboard.value(0)
            break

    tmr.deinit()

    while not samples.empty():
        samples.get()

def perform_hrv_analysis():
    global PPI_array, brightness
    PPI_array = []
    x1 = -1
    y1 = 32
    avg_size = 128
    buffer = array.array('H',[0]*avg_size)
    m0 = 65535 / 2
    a = 1 / 10
    disp_div = samplerate // 25
    disp_count = 0
    capture_length = samplerate * 30
    index = 0
    capture_count = 0
    subtract_old_sample = 0
    sample_sum = 0
    min_bpm = 30
    max_bpm = 200
    sample_peak = 0
    sample_index = 0
    previous_peak = 0
    previous_index = 0
    interval_ms = 0
    tmr = Timer(freq=samplerate, callback=read_adc)
    start_time = utime.time()
    while capture_count < capture_length:
        if not samples.empty():
            x = samples.get()
            disp_count += 1

            if disp_count >= disp_div:
                disp_count = 0
                m0 = (1 - a) * m0 + a * x
                y2 = int(32 * (m0 - x) / 14000 + 35)
                y2 = max(10, min(53, y2))
                x2 = x1 + 1

                oled.fill(0)
                oled.text("Collecting data...", 0, 20, 1)
                remaining_time = 30 - int(utime.time() - start_time)
                oled.fill_rect(0, 50, 128, 14, 0)
                oled.text(f"Time left: {remaining_time}s", 0, 50, 1)
                oled.text(f'Timer:  {int(capture_count/samplerate)}s', 18, 56, 0)
                oled.show()
                x1 = x2
                if x1 > 127:
                    x1 = -1
                y1 = y2

            if subtract_old_sample:
                old_sample = buffer[index]
            else:
                old_sample = 0
            sample_sum = sample_sum + x - old_sample

            if subtract_old_sample:
                sample_avg = sample_sum / avg_size
                sample_val = x
                if sample_val > (sample_avg * 1.05):
                    if sample_val > sample_peak:
                        sample_peak = sample_val
                        sample_index = capture_count

                else:
                    if sample_peak > 0:
                        if (sample_index - previous_index) > (60 * samplerate / min_bpm):
                            previous_peak = 0
                            previous_index = sample_index
                        else:
                            if sample_peak >= (previous_peak*0.8):
                                if (sample_index - previous_index) > (60 * samplerate / max_bpm):
                                    if previous_peak > 0:
                                        interval = sample_index - previous_index
                                        interval_ms = int(interval * 1000 / samplerate)
                                        PPI_array.append(interval_ms)
                                        brightness = 5
                                        led21.duty_u16(1000)  # Set maximum brightness
                                    previous_peak = sample_peak
                                    previous_index = sample_index
                    sample_peak = 0

            if brightness > 0:
                brightness -= 1
                led21.duty_u16(brightness * 13000)
            else:
                led21.duty_u16(0)

            buffer[index] = x
            capture_count += 1
            index += 1
            if index >= avg_size:
                index = 0
                subtract_old_sample = 1

    tmr.deinit()

    if len(PPI_array) >= 3:
        mean_PPI = meanPPI_calculator(PPI_array)
        mean_HR = meanHR_calculator(mean_PPI)
        SDNN = SDNN_calculator(PPI_array, mean_PPI)
        RMSSD = RMSSD_calculator(PPI_array)
        oled.fill(0)
        oled.text('MeanPPI:'+ str(int(mean_PPI)) +'ms', 0, 0, 1)
        oled.text('MeanHR:'+ str(int(mean_HR)) +'bpm', 0, 9, 1)
        oled.text('SDNN:'+str(int(SDNN)) +'ms', 0, 18, 1)
        oled.text('RMSSD:'+str(int(RMSSD)) +'ms', 0, 27, 1)
    else:
        oled.fill(0)
        oled.text('Error', 45, 10, 1)
        oled.text('Please restart', 8, 30, 1)
        oled.text('measurement', 20, 40, 1)
    oled.show()
    while rot_push.value():
        utime.sleep(0.1)

welcome_text()
rot_push.irq(trigger=Pin.IRQ_FALLING | Pin.IRQ_RISING, handler=button_interrupt)
rot_a.irq(trigger=Pin.IRQ_RISING | Pin.IRQ_FALLING, handler=encoder_interrupt)

while True:
    if mode == 0:
        display_menu()
    elif mode == 1:
        wait_for_start_message()
        measure_hr()
    elif mode == 2:
        wait_for_start_message()
        perform_hrv_analysis()
        mode = 0

