# Import necessary libraries

import serial
import time 
import tkinter as tk
from tkinter import messagebox, ttk, Toplevel
import threading
from collections import deque
import numpy as np
import serial.tools.list_ports
import matplotlib.pyplot as plt

# Identify current ports
ports = list(serial.tools.list_ports.comports())
for p in ports:
    print (p)


# Define the serial interface specifications 

port = 'COM3' # Adjust to your specific port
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
buffer_lock = threading.Lock() # Locks thread until finished

# Input Variables from User
pos_unit = None
positions = [] # Create list of positions
averages = {} # Create Dictionary for averages and relative positions
current_position_index = 0 # Index to keep of number of intervals
all_data_sets = [] # List to store all sets of data


# Create Input window for user to choose a command
def show_input_window():
    # Create Window for Input
    input_window = Toplevel(root)
    input_window.title("Input Command:")
    
    # Create Command Input
    command_label = tk.Label(input_window, text = "Select Command:")
    command_label.grid(row = 0, column = 50, padx = 10, pady = 5)
    
    # Create Commands Dropdown
    command_var = tk.StringVar(value = "Return Current Value")
    commands = ["Return Current Value", "Metric Units", "English Units", "Return Identification Code", "Read Serial Data"]
    command_menu = ttk.OptionMenu(input_window, command_var, commands[0], *commands)
    command_menu.grid(row = 5, column = 50, padx = 10, pady = 5)
        
    def submit_inputs():
         global command
         
         try:
             command = command_var.get()
             if command == 'Return Current Value':
                 send_command('?\r') # Command to return current value
             elif command == 'Metric Units':
                 send_command('MM\r') # Command to change indicator into Metric units
             elif command == 'English Units':
                 send_command('IN\r') # Command to change indicator into English units
             elif command == 'Return Identification Code':
                send_command('ID?\r') # Command to return the Type of Digital Indicator
             elif command == 'Read Serial Data':
                 input_window.destroy() # Closes input window early
                 show_parameter_window() # Opens parameter window to collect parameters
                
             input_window.destroy() # Closes window after submit
              
         except ValueError:
             messagebox.showerror("Input Error", "You should never see this pop-up")
        
    # Create Submit Button for when finished choosing command
    submit_button = tk.Button(input_window, text = "Submit", command = submit_inputs)
    submit_button.grid(row = 25, column = 50, padx = 10, pady = 10)
    
    
    input_window.grab_set()


# Send command to digital indicator
def send_command(order):
    try:
        # Initialize the serial connection 
        ser = serial.Serial(port, baudrate, bytesize, parity, stopbits, timeout) 
        if ser.is_open:
            print(f"serial port {port} is open.")
            
            # Send a command and read the response (If there is a response)
            ser.write(order.encode('ascii')) # Send command in ascii with <CR> 
            response = ser.readline().decode('ascii').strip() # Decode and read response
            
            # Some commands do not have a response
            if response:
                if response.startswith("ERR"):
                    print(f"Device Error: {response}") # Debug print for command errors
                else:
                    print(f"Response: {response}") # If response, prints response
                            
            time.sleep(measurment_interval) # Wait for indicator to respond
            
    # Add debug prints
    except serial.SerialException as e:
        print(f"serial communication error: {e}")
    except Exception as e:
        print(f"An error occured: {e}")
    finally: 
        if 'ser' in locals() and ser.is_open:
            ser.close()  # Ensure the serial port is closed when done
            print(f"Serial port {port} is closed.")


# Create loop that reads the current value to record a data set
def read_serial_data():
    try:
        # Initialize the serial connection 
        ser = serial.Serial(port, baudrate, bytesize, parity, stopbits, timeout) 
        
        while True:
        # Function to send a command and read the response 
            command = "?\r".encode('ascii') # Return current value command
            ser.write(command) # Send command in ascii with <CR> 
            response = ser.readline().decode('ascii').strip()  # Decode and read response
            
            if response:
                if response.startswith("ERR"): 
                    print(f"Device Error: {response}") # Debug print for command errors
                else:
                    if unit == "\u03BCm": # Checks units specified in parameter function
                        try:
                            value = float(response) * 1000 # Turn data into microns
                            # Collect data into a buffer
                            with buffer_lock:
                                buffer.append(value)
                            print(f"Recieved value: {value} {unit}")
                            pos_unit = "mm" # Assume intervals and length are in milimeters
                        except ValueError:
                            print(f"Invalid response: {response}")
                    elif unit == "in": # Checks units specified in parameter function
                        try:
                            value = float(response)
                            # Collect data into a buffer
                            with buffer_lock:
                                buffer.append(value)
                            print(f"Recieved value: {value} {unit}")
                            pos_unit = "in" # Assume intervals and length in inches
                        except ValueError:
                            print(f"Invalid response: {response}")
                          
            time.sleep(measurment_interval) # Read data at specified frequency 
            
    # Debug prints
    except serial.SerialException as e:
        print(f"serial communication error: {e}")
    except Exception as e:
        print(f"An error occured: {e}")
    finally: 
        if 'ser' in locals() and ser.is_open:
            ser.close()  # Ensure the serial port is closed when done
            print(f"Serial port {port} is closed.")


# The following functions are for function "read_serial_data"
# Records data point by averaging data of saved buffer
def calculate_average():
    global buffer, average_value, current_position_index, averages
    
    # if not all positions filled
    if current_position_index < len(positions):
        position = positions[current_position_index] # Increase position to next value
        if current_position_index == (len(positions) - 1): # If recoring last position
            messagebox.showinfo("Calculating Average", f"Calculating Average for position {position} {pos_unit}")
        else:
            messagebox.showinfo("Calculating Average", f"Calculating Average for position {position} {pos_unit} \nMove indicator to position {positions[current_position_index + 1]} {pos_unit}")
    else:
        messagebox.showinfo("All Positions Filled", "All positions have been filled with average values.")
        return
    
    with buffer_lock:
        # If there is data stored in the buffer
        if len(buffer) > 0:
            average_value = np.mean(buffer) # Average values in buffer
            print(f"Calculated average: {average_value}")
            averages[position] = average_value # Save average to relative position
            print(f"Saved Average {average_value} at position {position} {pos_unit}")
            current_position_index += 1 # Keep track of number of intervals measured
                
            if current_position_index == len(positions): # If all measurments are recorded
                display_final_averages() # Display Data
                all_data_sets.append(averages.copy()) # Save current set of data
                plot_averages() # Plot Data
        else: # If no data to calculate
            print("No data to calculate average.")
            messagebox.showwarning("No Data", "No data available to calculate average.")


# Display all recorded averages and their respective positions
def display_final_averages():
    final_averages = "\n".join([f"Position {pos} {pos_unit}: Average {avg} {unit}" for pos, avg in averages.items()])
    messagebox.showinfo("Final Averages", final_averages)
    

# Plot Data
def plot_averages():
    global all_data_sets
    plt.figure()
    
    # Create data sets
    for index, data_set in enumerate(all_data_sets):
        positions_sorted = sorted(data_set.keys())
        averages_sorted = [data_set[pos] for pos in positions_sorted]
        
        # Plot data
        plt.plot(positions_sorted, averages_sorted, marker = 'o', label = f'Adjusted Data Set {index + 1}')
    
    # Add Titles & Legends
    plt.title("Averages vs. Positions")
    plt.xlabel("Position (" + str(pos_unit) + ")")
    plt.ylabel("Adjusted Average Value (" + str(unit) + ")")
    plt.legend()
    plt.grid(True)
    plt.show()


# Create parameter window for user to choose units, stage, and interval
# Specifically for read_serial_data
def show_parameter_window():
    parameter_window = Toplevel(root)
    
    # Create dropdowns for user
    
    parameter_window.title("Input Parameters")
    
    # Unit Selection
    unit_label = tk.Label(parameter_window, text = "Indicator Units:")
    unit_label.grid(row = 0, column = 0, padx = 10, pady = 5)
    
    unit_var = tk.StringVar(value = "\u03BCm")
    units = ["\u03BCm", "in"]
    unit_menu = ttk.OptionMenu(parameter_window, unit_var, units[0], *units)
    unit_menu.grid(row = 5, column = 0, padx = 10, pady = 5)

    # Stage Input
    stage_label = tk.Label(parameter_window, text = "Select Stage Series:")
    stage_label.grid(row = 0, column = 50, padx = 10, pady = 5)
    
    stage_var = tk.StringVar(value = "PlanarDL 100")
    stages = ["PlanarDL 100", "PlanarDL 200", "PlanarDL 300"]
    stage_menu = ttk.OptionMenu(parameter_window, stage_var, stages[0], *stages)
    stage_menu.grid(row = 5, column = 50, padx = 10, pady = 5)
    
    # Measurment Interval input
    interval_label = tk.Label(parameter_window, text = "Measurment Interval:")
    interval_label.grid(row = 0, column = 1000, padx = 10, pady = 5)
    
    interval_var = tk.StringVar(value = "5 mm")
    intervals = ["5 mm", "10 mm", "25 mm"]
    interval_menu = ttk.OptionMenu(parameter_window, interval_var, intervals[0], *intervals)
    interval_menu.grid(row = 5, column = 1000, padx = 10, pady = 5)
    
    def submit_parameters():
        global unit, pos_unit, positions, averages, current_position_index
        
        # Sort submission data
        try:
            unit = unit_var.get()
            if unit == "\u03BCm":
                send_command("MM\r")
                pos_unit = "mm"
            elif unit == "in":
                send_command("IN\r")
                pos_unit = "in"
            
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
                
            # Create list of positions with zero in center
            positions = [round(-length + i * step_size, 2) for i in range(num_points)]
            averages = {position: None for position in positions}
            current_position_index = 0
            
            parameter_window.destroy()
            start_serial_thread()
            read_serial_data()
            
        except ValueError:
            messagebox.showerror("Input Error", "Please enter valid numeric values for length and number of data points.")
    # Create submit button
    submit_button2 = tk.Button(parameter_window, text = "Submit", command = submit_parameters)
    submit_button2.grid(row = 25, column = 50, padx = 10, pady = 10)
    
    parameter_window.grab_set()
    

# Allows read_serial_data to run in background without blocking main GUI thread
def start_serial_thread():
    serial_thread = threading.Thread(target = read_serial_data) # Create new thread
    serial_thread.daemon = True # Set thread as daemon (will not block program from exiting)
    serial_thread.start() # Starts execution of thread
    
    
# Setup GUI
root = tk.Tk() # Creating Main Window
root.title("Data Average")

frame = tk.Frame(root) # Creates frame widget for organization
frame.pack(pady = 45, padx = 40) # Adds frame to main window giving it space

# Create Calculate_Average Button
average_button = tk.Button(frame, text = "Calculate Average", command = calculate_average)
average_button.grid(row = 1, column = 0, columnspan = 2, pady=1, padx=5)

# Call input window after 100 ms
root.after(100, show_input_window)

# Create main loop
root.mainloop()