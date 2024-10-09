import serial
import time 
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk, Toplevel, font
import threading
from collections import deque
import numpy as np
import serial.tools.list_ports
import matplotlib.pyplot as plt

from AerotechPDF import aerotech_PDF
from AerotechDataCal import data_and_cal

ports = list(serial.tools.list_ports.comports())
for p in ports:
    print (p)

class Planar_DL():
    def __init__(self,axis, step_size, travel, units, test_type, st_serial, comments, stage, op, text_widget, window, **kwargs):
        self.axis = axis
        self.step_size = step_size
        self.travel = travel
        self.units = units
        self.test_type = test_type
        self.st_serial = st_serial
        self.comments = comments
        self.stage = stage
        self.op = op
        self.text_widget = text_widget
        self.window = window
        
    def setup_test(self):
        # Define the serial interface specifications 
        self.port = 'COM3' # Adjust to your specific port
        self.baudrate = 4800 
        self.bytesize = serial.SEVENBITS 
        self.parity = serial.PARITY_EVEN 
        self.stopbits = serial.STOPBITS_TWO
        self.timeout = 1 # Adjust as necessary 
        
        
        # Measurment frequency (Hz)
        self.frequency = 8 # Number of measurments per second
        self.measurment_interval = 1/self.frequency # Period between measurments
        
        
        # Create a buffer to store the last 1 seconds of data
        buffer_size = int(1 * self.frequency) # 1 second of data (8 data points)
        self.buffer = deque(maxlen = buffer_size) # Double ended queue to store buffer
        self.buffer_lock = threading.Lock() # Locks thread until finished

        self.positions = [] # Create list of positions
        self.averages = {} # Create Dictionary for averages and relative positions
        self.current_position_index = 0 # Index to keep of number of intervals
        self.all_data_sets = [] # List to store all sets of data
        
        if self.step_size == 5:
            self.num_points = int(( (self.length * 2) / 5) + 1)
        elif self.step_size == 10:
            self.num_points = int(( (self.length * 2) / 10) + 1)
        elif self.step_size == 25:
            self.num_points = int(( (self.length * 2) / 25) + 1)
            
        #num_points = int(num_points_entry.get().strip())
        
        #step_size = length * 2 / (num_points - 1)
        self.positions = [round(-self.length + i * self.step_size, 2) for i in range(self.num_points)]
        self.averages = {position: None for position in self.positions}
        
        if self.stage == 'PlanarDL 100':
            self.length = 100
        elif self.stage == 'PlanarDL 200':
            self.length = 200
        elif self.stage == 'PlanarDL 300':
            self.length = 300
        
        if self.units == "\u03BCm":
            self.send_command("MM\r")
        elif self.units == "in":
            self.send_command("IN\r")
    
    def test(self):
        # if not all positions filled
        while self.current_position_index < len(self.positions):
            self.position = self.positions[self.current_position_index] # Increase position to next value
            self.take_data()
            if self.current_position_index == (len(self.positions) - 1): # If recoring last position
                messagebox.showinfo("Calculating Average", f"Calculating Average for position {self.position} {pos_unit}")
            else:
                messagebox.showinfo("Calculating Average", f"Calculating Average for position {self.position} {pos_unit} \nMove indicator to position {self.positions[self.current_position_index + 1]} {pos_unit}")
        messagebox.showinfo("All Positions Filled", "All positions have been filled with average values.")
        return
    
    def send_command(self, order):
        try:
            # Initialize the serial connection 
            ser = serial.Serial(self.port, self.baudrate, self.bytesize, self.parity, self.stopbits, self.timeout) 
            if ser.is_open:
                print(f"serial port {self.port} is open.")
                
                ser.write(order.encode('ascii')) # Send command with <CR> 
                response = ser.readline().decode('ascii').strip() 
                
                if response:
                    if response.startswith("ERR"):
                        print(f"Device Error: {response}")
                                
                time.sleep(self.measurment_interval) # Read data at specified frequency 
                
        except serial.SerialException as e:
            print(f"serial communication error: {e}")
        except Exception as e:
            print(f"An error occured: {e}")
        finally: 
            if 'ser' in locals() and ser.is_open:
                ser.close()  # Ensure the serial port is closed when done
                print(f"Serial port {self.port} is closed.")
            self.start_serial_thread()

    def read_serial_data(self):
        global unit, pos_unit 
        try:
            # Initialize the serial connection 
            ser = serial.Serial(self.port, self.baudrate, self.bytesize, self.parity, self.stopbits, self.timeout) 
            if ser.is_open:
                print(f"serial port {self.port} is open.")
            while True:
                print('reading data')
            # Function to send a command and read the response 
                command = "?\r".encode('ascii')  # Return current value command
                ser.write(command) # Send command in ascii with <CR> 
                response = ser.readline().decode('ascii').strip() # Decode and read response
                
                if response:
                    if response.startswith("ERR"):
                        print(f"Device Error: {response}")
                    else:
                        if unit == "\u03BCm": # Checks units specified in parameter function
                            try:
                                value = float(response) * 1000 # Turn data into microns
                                # Collect data into a buffer
                                with self.buffer_lock:
                                    self.buffer.append(value)
                                print(f"Recieved value: {value} {unit}")
                                pos_unit = "mm" # Assume intervals and length are in milimeters
                            except ValueError:
                                print(f"Invalid response: {response}")
                        elif unit == "in": # Checks units specified in parameter function
                            try:
                                value = float(response)
                                with self.buffer_lock:
                                    self.buffer.append(value)
                                print(f"Recieved value: {value} {unit}")
                                pos_unit = "in" # Assume intervals and length in inches
                            except ValueError:
                                print(f"Invalid response: {response}")
                                
                time.sleep(self.measurment_interval) # Read data at specified frequency 
                
        except serial.SerialException as e:
            print(f"serial communication error: {e}")
        except Exception as e:
            print(f"An error occured: {e}")
        finally: 
            if 'ser' in locals() and ser.is_open:
                ser.close()  # Ensure the serial port is closed when done
                print(f"Serial port {self.port} is closed.")
                 
    def calculate_average(self):
        with self.buffer_lock:
            # if there is data store in the buffer
            if len(self.buffer) > 0:
                average_value = np.mean(self.buffer) # Average values in buffer
                print(f"Calculated average: {average_value} {unit}")
                self.averages[self.position] = average_value # Save average to relative position
                print(f"Saved Average {average_value} {unit} at position {self.position} {pos_unit}")
                self.current_position_index += 1 # Keep track of number of intervals measured
                    
                if self.current_position_index == len(self.positions): # If all measurments are recorded
                    self.display_final_averages() # Display Data
                    self.all_data_sets.append(self.averages.copy()) # Save current set of data
                    self.prompt_for_next_cycle() # Ask to record second set of data
            else: # If no data to calculate
                print("No data to calculate average.")
                messagebox.showwarning("No Data", "No data available to calculate average.")
    
    # Ask to record a second set of data      
    def prompt_for_next_cycle(self):
        if messagebox.askyesno("Next Cycle", "Do you want to collect another set of data?"):
            # Reset the current position index and averages for next cycle
            self.averages = {position:None for position in self.positions}
            self.current_position_index = 0 
        else:
            self.compare_data_sets()
        
    # Display all recorded averages and their respective positions
    def display_final_averages(self):
        final_averages = "\n".join([f"Position {pos} {pos_unit}: Average {avg} {unit}" for pos, avg in self.averages.items()])
        messagebox.showinfo("Final Averages", final_averages)
        #root.iconbitmap(r"AERO_RGB_CROPPED_NO_TEXT.ico")
    
    # Compare multiple data sets
    def compare_data_sets(self):
        if len(self.all_data_sets) < 2:
            messagebox.showinfo("Comparison", "Not enough data sets to compare.")
            return
        # Compare first and second data sets
        data_set1 = self.all_data_sets[0]
        data_set2 = self.all_data_sets[1]
        
        comparison = ""
        for pos in data_set1:
            comparison += f"Position {pos} mm:\n"
            comparison += f" Set 1 Average: {data_set1[pos]} {self.units}\n"
            comparison += f" Set 2 Average: {data_set2[pos]} {self.units}\n"
        
        messagebox.showinfo("Data Set Comparison", comparison)
        #root.iconbitmap(r"AERO_RGB_CROPPED_NO_TEXT.ico")
        self.calculate_slope()
        
    # Calculate slope error to process out
    def calculate_slope(self):
        self.adjusted_data_sets = []
        
        for index, data_set in enumerate(self.all_data_sets):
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
            
            self.adjusted_data_sets.append(dict(zip(positions_sorted, centered_averages)))
        
        for index, data_set in enumerate(self.adjusted_data_sets):
            positions_sorted = sorted(data_set.keys())
            averages_sorted = [data_set[pos] for pos in positions_sorted]
        
        self.current_date = datetime.date.today()
        self.current_time = datetime.datetime.now().time()
        
        # Plot the adjusted data sets
        pdf = aerotech_PDF(self.test_type, self.st_serial, self.current_date, self.current_time, self.axis, self.travel, self.step_size, self.units, self.comments, self.op)
        
        pdf.planar_pdf()
# =============================================================================
# def plot_adjusted_averages(adjusted_data_sets):
#     global stage
#     plt.figure()
#     
#     
#         # Plot data
#         plt.plot(positions_sorted, averages_sorted, marker = 'o', label = f'Adjusted Data Set {index + 1}')
#     # Create titles
#     plt.title("Processed Data vs. Positions")
#     plt.xlabel("Position (" + str(pos_unit) + ")")
#     plt.ylabel("Processed Data (" + str(unit) + ")")
#     
#     # Create timestamp
#     timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
#     
#     plt.text(0.01, 1.1, f'Date: {timestamp}', transform = plt.gca().transAxes, fontsize = 10, color = 'gray', ha = 'center')
#     
#     plt.legend()
#     plt.grid(True)
#     plt.show()
#     
#     if len(adjusted_data_sets) >= 2:
#         data_set1 = adjusted_data_sets[0]
#         data_set2 = adjusted_data_sets[1]
#         
#         # Calculate the differences between the two data sets
#         differences = {pos: data_set2[pos] - data_set1[pos] for pos in data_set1}
#         
#         # Plot the differences
#         plt.figure()
#         positions_sorted = sorted(differences.keys())
#         differences_sorted = [differences[pos] for pos in positions_sorted]
#         
#         plt.plot(positions_sorted, differences_sorted, marker = 'o', label = 'Stage Flatness')
#         
#         # Plot flatness limits depending on stage
#         if stage == "PlanarDL 100":
#             plt.axhline(y = 1, color = 'r', linestyle = 'dashed')
#             plt.axhline(y = -1, color = 'r', linestyle = 'dashed')
#         elif stage == "PlanarDL 200":
#             plt.axhline(y = 1.5, color = 'r', linestyle = 'dashed')
#             plt.axhline(y = -1.5, color = 'r', linestyle = 'dashed')
#         elif stage == "PlanarDL 300":
#             plt.axhline(y = 2, color = 'r', linestyle = 'dashed')
#             plt.axhline(y = -2, color = 'r', linestyle = 'dashed')
#         
#         plt.title("Flatness vs Position")
#         plt.xlabel("Position (" + str(pos_unit) + ")")
#         plt.ylabel("Flatness (" + str(unit) + ")")
#         
#         flat_output = max(differences_sorted) - min(differences_sorted)
#         
#         plt.text(0.01, 1.1, f'Date: {timestamp}', transform = plt.gca().transAxes, fontsize = 10, color = 'gray', ha = 'center')
#         plt.text(0.8, 1.1, f'Flatness: {flat_output} {unit}', transform = plt.gca().transAxes, fontsize = 10, color = 'black', ha = 'center')
#         
#         plt.legend()
#         plt.grid(True)
#         plt.show()
# =============================================================================


   
    def start_serial_thread(self):
        serial_thread = threading.Thread(target = self.read_serial_data)
        serial_thread.daemon = True
        serial_thread.start()
    
    
    def take_data(self):
        data = tk.Toplevel(self.window)
        data.title('Take Data')
        data.configure(bg='white')
        
        custom_font = font.Font(family="Times New Roman", size=12, weight="bold", slant="italic")
        
        label = tk.Label(data, text="Move to next positon and click OK to take data", bg='white', font=custom_font)
        label.grid(row=0, column=0, columnspan=2, padx=20, pady=10)
        
        def on_ok():
            data.result = 'OK'
            self.calculate_average()
            data.destroy()
        
        def on_cancel():
            data.result = "Cancel"
            data.destroy()
            data.destroy()
            self.window.focus_set()
            return "Cancel"
            
        button_ok = tk.Button(data, text="Yes", width=10, height=2, command=on_ok)
        button_ok.grid(row=2, column=0, padx=10, pady=10)
        
        data.bind("<Return>", on_ok)  # Bind Enter key to the OK button
        
        button_cancel = tk.Button(data, text="No", width=10, height=2, command=on_cancel)
        button_cancel.grid(row=2, column=1, padx=10, pady=10)
        
        data.resizable(False, False)

        screen_width = data.winfo_screenwidth()
        screen_height = data.winfo_screenheight()

        padding = 40
        width = label.winfo_reqwidth()
        height = label.winfo_reqheight() + button_ok.winfo_reqheight()

        cal_width = width + padding
        cal_height = height + padding

        x_cordinate = int((screen_width / 2) - (cal_width / 2))
        y_cordinate = int((screen_height / 2) - (cal_height / 2))

        data.geometry("{}x{}+{}+{}".format(cal_width, cal_height, x_cordinate, y_cordinate))
            
        data.focus_set()
        data.result = None
        data.wait_window()
        
        return data.result