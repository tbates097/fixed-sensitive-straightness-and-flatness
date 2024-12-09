# -*- coding: utf-8 -*-
"""
Created on Fri Jul 26 11:43:12 2024

@author: nsimko
"""

import serial
import time 
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk, Toplevel
import threading
from collections import deque
import numpy as np
import serial.tools.list_ports
import matplotlib.pyplot as plt

ports = list(serial.tools.list_ports.comports())
for p in ports:
    print (p)


# Define the serial interface specifications 
port = 'COM4' # Adjust to your specific port
baudrate = 4800 
bytesize = serial.SEVENBITS 
parity = serial.PARITY_EVEN 
stopbits = serial.STOPBITS_TWO
timeout = 1 # Adjust as necessary 


# Measurment frequency (Hz)
frequency = 8 # Number of measurments per second
measurment_interval = 1/frequency # Period between measurments


# Create a buffer to store the last 1 seconds of data
buffer_size = int(1 * frequency) # 1 second of data (8 data points)
buffer = deque(maxlen = buffer_size) # Double ended queue to store buffer
buffer_lock = threading.Lock() # 


# Input Variables from User
length = None
num_points = None
unit = None
pos_unit = None
units = None
units_answer = None
positions = []
averages = {}
current_position_index = 0
all_data_sets = [] # List to store all sets of data


def send_command(order):
    print(f'Order: {order}')
    try:
        # Initialize the serial connection 
        ser = serial.Serial(port, baudrate, bytesize, parity, stopbits, timeout) 
        if ser.is_open:
            print(f"serial port {port} is open.")
            
            ser.write(order.encode('ascii')) # Send command with <CR> 
            response = ser.readline().decode('ascii').strip() 
            
            if response:
                if response.startswith("ERR"):
                    print(f"Device Error: {response}")
                            
            time.sleep(measurment_interval) # Read data at specified frequency 
            
    except serial.SerialException as e:
        print(f"serial communication error: {e}")
    except Exception as e:
        print(f"An error occured: {e}")
    finally: 
        if 'ser' in locals() and ser.is_open:
            ser.close()  # Ensure the serial port is closed when done
            print(f"Serial port {port} is closed.")
        start_serial_thread()

def read_serial_data():
    global unit, pos_unit 
    try:
        # Initialize the serial connection 
        ser = serial.Serial(port, baudrate, bytesize, parity, stopbits, timeout) 
        if ser.is_open:
            print(f"serial port {port} is open.")
        while True:
            print('reading data')
        # Function to send a command and read the response 
            command = "?\r".encode('ascii')
            ser.write(command) # Send command with <CR> 
            response = ser.readline().decode('ascii').strip() 
            print(f'Response: {response}')
            if response:
                if response.startswith("ERR"):
                    print(f"Device Error: {response}")
                else:
                    if unit == "\u03BCm":
                        try:
                            value = float(response) * 1000 # Turn data into microns
                            with buffer_lock:
                                buffer.append(value)
                            print(f"Recieved value: {value} {unit}")
                            pos_unit = "mm"
                        except ValueError:
                            print(f"Invalid response: {response}")
                    elif unit == "in":
                        try:
                            value = float(response)
                            with buffer_lock:
                                buffer.append(value)
                            print(f"Recieved value: {value} {unit}")
                            pos_unit = "in"
                        except ValueError:
                            print(f"Invalid response: {response}")
                            
            time.sleep(measurment_interval) # Read data at specified frequency 
            
    except serial.SerialException as e:
        print(f"serial communication error: {e}")
    except Exception as e:
        print(f"An error occured: {e}")
    finally: 
        if 'ser' in locals() and ser.is_open:
            ser.close()  # Ensure the serial port is closed when done
            print(f"Serial port {port} is closed.")
           
            
def calculate_average():
    global buffer, average_value, current_position_index, averages, slope
    # if not all positions filled
    if current_position_index < len(positions):
        position = positions[current_position_index]
        if current_position_index == (len(positions) - 1):
            messagebox.showinfo("Calculating Average", f"Calculating Average for position {position} {pos_unit}")
        else:
            messagebox.showinfo("Calculating Average", f"Calculating Average for position {position} {pos_unit} \nMove indicator to position {positions[current_position_index + 1]} {pos_unit}")
    else:
        messagebox.showinfo("All Positions Filled", "All positions have been filled with average values.")
        return
    
    with buffer_lock:
        # if there is data store in the buffer
        if len(buffer) > 0:
            average_value = np.mean(buffer)
            print(f"Calculated average: {average_value} {unit}")
            averages[position] = average_value
            print(f"Saved Average {average_value} {unit} at position {position} {pos_unit}")
            current_position_index += 1
                
            if current_position_index == len(positions):
                display_final_averages()
                all_data_sets.append(averages.copy()) # Save current set of data
                prompt_for_next_cycle()
        else:
            print("No data to calculate average.")
            messagebox.showwarning("No Data", "No data available to calculate average.")
    
            
def prompt_for_next_cycle():
    global current_position_index, averages
    
    if messagebox.askyesno("Next Cycle", "Do you want to collect another set of data?"):
        # Reset the current position index and averages for next cycle
        averages = {position:None for position in positions}
        current_position_index = 0 
    else:
        compare_data_sets()
        root.destroy()
    
    
def display_final_averages():
    final_averages = "\n".join([f"Position {pos} {pos_unit}: Average {avg} {unit}" for pos, avg in averages.items()])
    messagebox.showinfo("Final Averages", final_averages)
    #root.iconbitmap(r"AERO_RGB_CROPPED_NO_TEXT.ico")
    
    
def compare_data_sets():
    if len(all_data_sets) < 2:
        messagebox.showinfo("Comparison", "Not enough data sets to compare.")
        return
    # Compare first and second data sets
    data_set1 = all_data_sets[0]
    data_set2 = all_data_sets[1]
    
    comparison = ""
    for pos in data_set1:
        comparison += f"Position {pos} mm:\n"
        comparison += f" Set 1 Average: {data_set1[pos]} {unit}\n"
        comparison += f" Set 2 Average: {data_set2[pos]} {unit}\n"
    
    messagebox.showinfo("Data Set Comparison", comparison)
    #root.iconbitmap(r"AERO_RGB_CROPPED_NO_TEXT.ico")
    calculate_slope()
    
    
def calculate_slope():
    global all_data_sets
    adjusted_data_sets = []
    
    for index, data_set in enumerate(all_data_sets):
        positions_sorted = sorted(data_set.keys())
        averages_sorted = [data_set[pos] for pos in positions_sorted]
        
        # Perform linear regression to calculate the slope
        coefficients = np.polyfit(positions_sorted, averages_sorted, 1)
        slope = coefficients[0]
        intercept = coefficients[1]
        
        messagebox.showinfo(f"Slope of Data Set {index + 1}", f"Slope: {slope}")
        
        # Adjust each data point by removing the slope
        adjusted_averages = [avg - slope * pos for pos, avg in zip(positions_sorted, averages_sorted)]
        
        # Center the data around zero by subtracting the average of the adjusted data
        adjusted_average = np.mean(adjusted_averages)
        centered_averages = [adj_avg - adjusted_average for adj_avg in adjusted_averages]
        
        adjusted_data_sets.append(dict(zip(positions_sorted, centered_averages)))
        
    # Plot the adjusted data sets
    plot_adjusted_averages(adjusted_data_sets)
    
def plot_adjusted_averages(adjusted_data_sets):
    global stage
    plt.figure()
    
    for index, data_set in enumerate(adjusted_data_sets):
        positions_sorted = sorted(data_set.keys())
        averages_sorted = [data_set[pos] for pos in positions_sorted]
        
        plt.plot(positions_sorted, averages_sorted, marker = 'o', label = f'Adjusted Data Set {index + 1}')
    
    plt.title("Processed Data vs. Positions")
    plt.xlabel("Position (" + str(pos_unit) + ")")
    plt.ylabel("Processed Data (" + str(unit) + ")")
    
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    plt.text(0.01, 1.1, f'Date: {timestamp}', transform = plt.gca().transAxes, fontsize = 10, color = 'gray', ha = 'center')
    
    plt.legend()
    plt.grid(True)
    plt.show()
    
    if len(adjusted_data_sets) >= 2:
        data_set1 = adjusted_data_sets[0]
        data_set2 = adjusted_data_sets[1]
        
        # Calculate the differences between the two data sets
        differences = {pos: data_set2[pos] - data_set1[pos] for pos in data_set1}
        
        # Plot the differences
        plt.figure()
        positions_sorted = sorted(differences.keys())
        differences_sorted = [differences[pos] for pos in positions_sorted]
        
        plt.plot(positions_sorted, differences_sorted, marker = 'o', label = 'Stage Flatness')
        
        # Plot flatness limits depending on stage
        if stage == "PlanarDL 100":
            plt.axhline(y = 1, color = 'r', linestyle = 'dashed')
            plt.axhline(y = -1, color = 'r', linestyle = 'dashed')
        elif stage == "PlanarDL 200":
            plt.axhline(y = 1.5, color = 'r', linestyle = 'dashed')
            plt.axhline(y = -1.5, color = 'r', linestyle = 'dashed')
        elif stage == "PlanarDL 300":
            plt.axhline(y = 2, color = 'r', linestyle = 'dashed')
            plt.axhline(y = -2, color = 'r', linestyle = 'dashed')
        
        plt.title("Flatness vs Position")
        plt.xlabel("Position (" + str(pos_unit) + ")")
        plt.ylabel("Flatness (" + str(unit) + ")")
        
        max_flat = max(differences_sorted)
        
        plt.text(0.01, 1.1, f'Date: {timestamp}', transform = plt.gca().transAxes, fontsize = 10, color = 'gray', ha = 'center')
        plt.text(0.8, 1.1, f'Max Flatness: {max_flat} {unit}', transform = plt.gca().transAxes, fontsize = 10, color = 'black', ha = 'center')
        
        plt.legend()
        plt.grid(True)
        plt.show()

def show_input_window():
    input_window = tk.Toplevel(root)
    input_window.title("Input Parameters")
    #root.iconbitmap(r"AERO_RGB_CROPPED_NO_TEXT.ico")
    
    # Unit Selection
    unit_label = tk.Label(input_window, text = "Indicator Units:")
    unit_label.grid(row = 0, column = 0, padx = 10, pady = 5)
    
    unit_var = tk.StringVar(value = "\u03BCm")
    units = ["\u03BCm", "in"]
    unit_menu = ttk.OptionMenu(input_window, unit_var, units[0], *units)
    unit_menu.grid(row = 5, column = 0, padx = 10, pady = 5)

    # Stage Input
    stage_label = tk.Label(input_window, text = "Select Stage Series:")
    stage_label.grid(row = 0, column = 50, padx = 10, pady = 5)
    
    stage_var = tk.StringVar(value = "PlanarDL 100")
    stages = ["PlanarDL 100", "PlanarDL 200", "PlanarDL 300"]
    stage_menu = ttk.OptionMenu(input_window, stage_var, stages[0], *stages)
    stage_menu.grid(row = 5, column = 50, padx = 10, pady = 5)
    
    # Number of data points input
    interval_label = tk.Label(input_window, text = "Measurment Interval:")
    interval_label.grid(row = 0, column = 1000, padx = 10, pady = 5)
    
    #num_points_label = tk.Label(input_window, text = "Number of data points:")
    #num_points_label.grid(row = 0, column = 1000, padx = 10, pady = 5)
    
    #num_points_entry = tk.Entry(input_window)
    #num_points_entry.grid(row = 5, column = 1000, padx = 10, pady = 5)
    
    interval_var = tk.StringVar(value = "5 mm")
    intervals = ["5 mm", "10 mm", "25 mm"]
    interval_menu = ttk.OptionMenu(input_window, interval_var, intervals[0], *intervals)
    interval_menu.grid(row = 5, column = 1000, padx = 10, pady = 5)
    
    def submit_inputs():
        global unit, stage, positions, averages, current_position_index
        
        try:
            unit = unit_var.get()
            if unit == "\u03BCm":
                send_command("MM\r")
            elif unit == "in":
                send_command("IN\r")
            
            stage = stage_var.get()
            if stage == 'PlanarDL 100':
                length = 100
            elif stage == 'PlanarDL 200':
                length = 200
            elif stage == 'PlanarDL 300':
                length = 300
                
            interval = interval_var.get()
            
            if interval == "5 mm":
                num_points = int(( (length * 2) / 5) + 1)
                step_size = int(5)
            elif interval == "10 mm":
                num_points = int(( (length * 2) / 10) + 1)
                step_size = int(10)
            elif interval == "25 mm":
                num_points = int(( (length * 2) / 25) + 1)
                step_size = int(25)
                
            #num_points = int(num_points_entry.get().strip())
            
            #step_size = length * 2 / (num_points - 1)
            positions = [round(-length + i * step_size, 2) for i in range(num_points)]
            averages = {position: None for position in positions}
            current_position_index = 0
            
            input_window.destroy()
            
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid numeric values for length and number of data points.")
        
    submit_button = tk.Button(input_window, text = "Submit", command = submit_inputs)
    submit_button.grid(row = 25, column = 50, padx = 10, pady = 10)
    
    input_window.grab_set()
   
def start_serial_thread():
    serial_thread = threading.Thread(target = read_serial_data)
    serial_thread.daemon = True
    serial_thread.start()
    
    
# Setup GUI
root = tk.Tk()
root.title("Data Average")

frame = tk.Frame(root)
frame.pack(pady = 45, padx = 40)

average_button = tk.Button(frame, text = "Calculate Average", command = calculate_average)
average_button.grid(row = 1, column = 0, columnspan = 2, pady=1, padx=5)
#root.iconbitmap(r"AERO_RGB_CROPPED_NO_TEXT.ico")
#root.after(100, initialize_positions)

root.after(100, show_input_window)

# Start reading data in a seperate thread
#start_serial_thread()

root.mainloop()