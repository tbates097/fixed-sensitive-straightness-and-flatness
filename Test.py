import serial
import time 
from datetime import datetime
import tkinter as tk
import tkinter.filedialog
from tkinter import messagebox, simpledialog, ttk, Toplevel, font
import threading
from collections import deque
import numpy as np
import serial.tools.list_ports
import matplotlib.pyplot as plt
import socket
import gc
import sys

from AerotechPDF import aerotech_PDF
from AerotechDataCal import data_and_cal

sys.path.append(r"K:\10. Released Software\Systems Manufacturing Support\Shared")
#sys.path.append(r"C:\Users\tbates\Python\shared")
from Logger import TextLogger
from SerialHandler import serial_com

class straightness_flatness():
    """
    Class for running a straightness and flatness test.

    Parameters
    ----------
    axis : str
        Axis to test (e.g. 'X', 'Y', 'Z')
    step_size : float
        Step size in selected units
    travel : float
        Total travel distance in selected units
    units : str
        Units of measurement (e.g. 'mm', 'in', 'deg')
    test_type : str
        Type of test (e.g. 'bidirectional', 'unidirectional')
    st_serial : str
        Serial number of stage
    comments : str
        Comments to include in the test report
    stage : str
        Stage type (e.g. 'ATS100', 'ATS110')
    op : str
        Operator performing the test
    text_widget : tkinter.Text
        Text widget to log output to
    window : tkinter.Tk
        Main window for the application
    **kwargs
        Additional keyword arguments

    Attributes
    ----------
    steps : list
        List of positions to test
    raw_pos : list
        List of raw position data
    raw_forward_data : list
        List of raw forward data
    data_accuracy : list
        List of accuracy data
    results : dict
        Dictionary of results
    dwell : int
        Time to dwell at each position in seconds
    num_points : int
        Number of points to test
    """

    def __init__(self, axis, step_size, travel, units, test_type, st_serial, comments, stage, op, text_widget, window, preload, **kwargs):
        """
        Initialize the class.
        """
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
        self.preload = preload

        # Set the rounding decimal based on the units
        self.rounding = 3 if self.units == 'mm' else 6

        self.text_logger = TextLogger(text_widget)
        sys.stdout = self.text_logger
        
    def setup_test(self, reenable_run_button, plot_callback=None):
        """
        Setup the test parameters and start the test.
        
        Parameters
        ----------
        plot_callback : function, optional
            Callback function to update the plot. Takes three parameters:
            positions, measurements, and detrended data.
        """
        self.plot_callback = plot_callback
        self.reenable_run_button = reenable_run_button
        
        # Clear any existing data
        self.steps = []
        self.raw_pos = []
        self.raw_forward_data = []
        self.data_accuracy = []
        self.results = {}
        self.detrended_data = [0]
        
        self.dwell = 2  # Dwell time in seconds
        self.num_points = int((self.travel / self.step_size) + 1)

        # Create list of positions
        self.steps = [round(-self.travel + i * self.step_size, 2) for i in range(self.num_points)]

        # Initialize the serial communication
        self.read_data = serial_com(self.dwell, self.text_widget, units=self.units)
        if self.read_data.USB_port is None:
            messagebox.showerror("USB Error", "USB port not found. Please install driver and run the program again")
            self.reenable_run_button()
            return

        # Start the test
        self.test()
        
    def test(self):
        """
        This function starts the test and prompts the user to move to the
        starting position. Then it starts the data collection and prompts the
        user to move to the next position. This is repeated until all the
        positions have been tested. Finally, it stops the test and plots the data.

        Parameters
        ----------
        None

        Returns
        -------
        None
        """
        start = messagebox.askokcancel(
                        'Start Test',
                        f'Move {self.axis} to start position and click OK'
                    )
        
        if start:
            time.sleep(2)
            
            # Initialize the position list
            self.raw_pos = []
            self.raw_pos.append(0)
            
            self.collect_and_process_data()
            
            while True:
                move = messagebox.askokcancel(
                                'Next Position',
                                f'Move {self.axis} to next position and click OK'
                            )
                time.sleep(2)
                if move:
                    self.update_position_feedback()
                    self.collect_and_process_data()
                else:
                    break
                
                if len(self.raw_pos) == self.num_points:
                    break
                    
            # Perform final detrending calculation
            self.detrended_data = self.detrend_data(self.raw_forward_data, is_final=True)
            
            # Update plot one final time with the final detrended data
            if self.plot_callback:
                self.plot_callback(self.raw_pos, self.raw_forward_data, self.detrended_data)
            
            self.current_date = datetime.now().strftime("%Y-%m-%d")
            self.current_time = datetime.now().strftime("%H:%M:%S")
            data_file = data_and_cal(self.test_type, self.st_serial, self.current_date, self.current_time, self.axis, self.stage, self.step_size, self.raw_pos, self.units, self.op, self.rounding, self.preload, forward_data=self.raw_forward_data)
            data_file.basic_data_file()

            pdf_file = aerotech_PDF(self.test_type, self.st_serial, self.current_date, self.current_time, self.axis, self.stage, self.step_size, self.raw_pos, self.units, self.comments, self.travel, self.op, self.rounding, self.preload, forward=self.detrended_data, pk_pk=self.peak_to_peak)
            pdf_file.planar_pdf()

            # Re-enable the run button in the UI
            self.window.after(0, lambda: self.window.nametowidget('.!frame.!button').config(state=tk.NORMAL))
            
            messagebox.showinfo(
                'Test Complete',
                rf'Test complete. Results saved to O:\MA Planar Flatness Test\{self.st_serial}'
            )
        else:
            # Re-enable the run button if test is cancelled
            self.window.after(0, lambda: self.window.nametowidget('.!frame.!button').config(state=tk.NORMAL))
            return

    def import_and_plot_data(self, plot_callback=None):
        """
        Prompts the user to select a .dat file, parses it, processes the data,
        and generates the plot and PDF report.
        """
        # Prompt user to select a .dat file
        file_path = tkinter.filedialog.askopenfilename(
            title="Select .dat file",
            filetypes=[("DAT files", "*.dat"), ("All files", "*.*")]
        )
        if not file_path:
            return  # User cancelled

        # Parse the .dat file
        positions = []
        measurements = []
        with open(file_path, 'r') as f:
            lines = f.readlines()
            data_section = False
            for line in lines:
                if line.strip() == ":START":
                    data_section = True
                    continue
                if data_section:
                    if not line.strip():
                        continue
                    parts = line.strip().split()
                    if len(parts) >= 2:
                        try:
                            positions.append(float(parts[0]))
                            measurements.append(float(parts[1]))
                        except ValueError:
                            continue  # Skip lines that can't be parsed

        if not positions or not measurements:
            messagebox.showerror("Import Error", "No valid data found in the selected file.")
            return

        # Store data in class attributes
        self.raw_pos = positions
        self.raw_forward_data = measurements

        # Detrend data
        self.detrended_data = self.detrend_data(self.raw_forward_data, is_final=True)

        # Plot using callback if provided
        if plot_callback:
            plot_callback(self.raw_pos, self.raw_forward_data, self.detrended_data)

        # Generate PDF report
        self.current_date = datetime.now().strftime("%Y-%m-%d")
        self.current_time = datetime.now().strftime("%H:%M:%S")
        data_file = data_and_cal(self.test_type, self.st_serial, self.current_date, self.current_time, self.axis, self.stage, self.step_size, self.raw_pos, self.units, self.op, self.rounding, self.preload, forward_data=self.raw_forward_data)
        data_file.basic_data_file()
        pdf_file = aerotech_PDF(self.test_type, self.st_serial, self.current_date, self.current_time, self.axis, self.stage, self.step_size, self.raw_pos, self.units, self.comments, self.travel, self.op, self.rounding, self.preload, forward=self.detrended_data, pk_pk=max(self.detrended_data) - min(self.detrended_data))
        pdf_file.planar_pdf()

        messagebox.showinfo('Success', 'Plots have been generated!')

    def update_position_feedback(self):
        """
        Update the position feedback by appending the next position
        to the list of raw positions based on the step size.
        """
        # Calculate the next position by adding the step size to the last position
        pos = self.raw_pos[-1] + self.step_size
        
        # Append the calculated position to the raw positions list
        self.raw_pos.append(pos)

    def collect_and_process_data(self):
        """
        Collect and process the data from the serial device.
        
        This function reads the data from the serial device and then calls
        the record_data function to process the data.
        """
        if self.units == 'mm':
            data = self.read_data.usb_reading()
        else:
            data = self.read_data.usb_reading()

        self.record_data(data)      
    
    
    def record_data(self, data):
        """
        Records the data from the serial device and processes it
        
        Records the data from the serial device and updates the plot through
        the callback function if provided.
        """
        # Append the new reading
        self.raw_forward_data.append(data)
        
        # Calculate detrended data
        detrended_data = self.detrend_data(self.raw_forward_data)
        
        # Update plot through callback if provided
        if self.plot_callback:
            self.plot_callback(self.raw_pos, self.raw_forward_data, detrended_data)
        
        # Calculate and display the peak-to-peak value of the raw data
        peak_to_peak = max(detrended_data) - min(detrended_data)
        accuracy = str(round(peak_to_peak, self.rounding))

        # Display accuracy results
        self.display_results(f'{accuracy}')
    
    def detrend_data(self, data, is_final=False):
        """
        Detrends the data by removing a linear trend and centers about zero.
        
        For live updates (is_final=False):
        - Uses a simple two-point line between first and current point
        - Shows relative deviation from this line
        - Centers the deviations about zero
        
        For final calculation (is_final=True):
        - Performs proper linear fit using all points
        - Removes trend and centers about zero

        Parameters
        ----------
        data : list
            The data to be detrended
        is_final : bool
            Whether this is the final calculation (True) or a live update (False)

        Returns
        -------
        list
            The detrended and centered data
        """
        if len(data) <= 1:
            self.detrended_data = [0]
            return self.detrended_data

        x = self.raw_pos
        
        if is_final:
            # Convert data to numpy arrays for better handling
            x_array = np.array(x)
            y_array = np.array(data)

            # Fit a line to the data
            coefficients = np.polyfit(x_array, y_array, 1)
            slope = coefficients[0]
            intercept = coefficients[1]
            
            # Calculate the linear trend
            trend = slope * x_array + intercept
            
            # Remove trend
            detrended = y_array - trend
            
            # Center about zero
            mean_value = np.mean(detrended)
            self.detrended_data = list(detrended - mean_value)
            
            # Calculate final statistics
            min_val = min(self.detrended_data)
            max_val = max(self.detrended_data)
            self.peak_to_peak = max_val - min_val
            
        else:
            # Live update - use simple two-point line
            if len(data) >= 2:
                # Convert to numpy arrays for better handling
                x_array = np.array(x)
                y_array = np.array(data)
                
                # Calculate slope between first and current point
                x1, x2 = x_array[0], x_array[-1]
                y1, y2 = y_array[0], y_array[-1]
                slope = (y2 - y1) / (x2 - x1) if x2 != x1 else 0
                intercept = y1 - slope * x1
                
                # Calculate deviations from this line
                trend = slope * x_array + intercept
                detrended = y_array - trend
                
                # Center about zero
                mean_value = np.mean(detrended)
                self.detrended_data = list(detrended - mean_value)
            else:
                self.detrended_data = [0]

        return self.detrended_data
    
    def prompt_user(self, message):
        """
        Prompts the user to enter some text and returns the user's response.

        Parameters
        ----------
        message : str
            The message to display to the user

        Returns
        -------
        str
            The user's response
        """
        # Display the message to the user
        self.text_logger.write(message)

        # Clear the text widget
        self.text_widget.delete(1.0, tk.END)

        # Read the user's response
        return self.text_logger.read_input()        
    
    def display_results(self, message):
        """
        Displays the results of the test in the text widget.

        Parameters
        ----------
        message : str
            The message to display in the text widget
        """
        # Enable text widget for writing
        self.text_widget.config(state=tk.NORMAL)

        # Clear the text widget
        self.text_widget.delete(1.0, tk.END)

        # Disable text widget for writing
        self.text_widget.config(state=tk.DISABLED)

        # Write the message to the text widget
        self.text_logger.write(message)

    def open_message_box(self, title, message, ok_text="OK", cancel_text="Cancel"):
        """
        Opens a message box with a title, message, and two buttons (OK and Cancel).

        Parameters
        ----------
        title : str
            The title of the message box
        message : str
            The message to display in the message box
        ok_text : str
            The text to display on the OK button
        cancel_text : str
            The text to display on the Cancel button

        Returns
        -------
        str
            The result of the message box ("OK" or "Cancel")
        """
        box = tk.Toplevel(self.window)
        box.title(title)
        box.configure(bg='white')

        # Create a custom font for the label
        custom_font = font.Font(family="Times New Roman", size=12, weight="bold", slant="italic")
        label = tk.Label(box, text=message, bg='white', font=custom_font)
        label.grid(row=0, column=0, columnspan=2, padx=20, pady=10)

        # Create the OK and Cancel buttons
        def on_ok():
            box.result = "OK"
            box.destroy()

        def on_cancel():
            box.result = "Cancel"
            box.destroy()

        button_ok = tk.Button(box, text=ok_text, width=10, height=2, command=on_ok)
        button_ok.grid(row=1, column=0, padx=10, pady=10)

        button_cancel = tk.Button(box, text=cancel_text, width=10, height=2, command=on_cancel)
        button_cancel.grid(row=1, column=1, padx=10, pady=10)

        # Set the size of the message box based on the size of the label and buttons
        box.resizable(False, False)

        screen_width = box.winfo_screenwidth()
        screen_height = box.winfo_screenheight()

        padding = 40
        width = label.winfo_reqwidth()
        height = label.winfo_reqheight() + button_ok.winfo_reqheight()

        box_width = width + padding
        box_height = height + padding

        x_cordinate = int((screen_width / 2) - (box_width / 2))
        y_cordinate = int((screen_height / 2) - (box_height / 2))

        box.geometry("{}x{}+{}+{}".format(box_width, box_height, x_cordinate, y_cordinate))
        box.focus_set()
        box.result = None
        box.wait_window()

        return box.result
    
    def connect_to_server(self, retry_count=5, delay=1):
        """
        Attempts to connect to the server with retries.

        Parameters
        ----------
        retry_count : int, optional
            The number of times to retry connecting to the server. Defaults to 5.
        delay : int, optional
            The number of seconds to wait before retrying. Defaults to 1.

        Returns
        -------
        socket.socket
            The connected socket object if successful, None otherwise
        """
        # Make sure retry_count is an integer
        if not isinstance(retry_count, int):
            raise TypeError("retry_count must be an integer")
    
        # Attempt to connect to the server with retries
        for attempt in range(retry_count):
            try:
                # Create a new socket object
                self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                # Attempt to connect to the server
                self.client_socket.connect((socket.gethostname(), 1234))
                #print("Connected to server successfully.")
                return self.client_socket
            except socket.error as e:
                # Print an error message if connection fails
                print(f"Failed to connect to server: {e}. Retrying in {delay} seconds...")
                # Wait for the specified delay before retrying
                time.sleep(delay)
        # Print a final error message if all retries fail
        print("Failed to connect to server after multiple attempts.")
        return None

    def send_data(self):
        """
        Sends the current data point to the server for plotting.
        """
        try:
            # Send the current position
            pos_data = f"feedback:{self.raw_pos[-1]}"
            self.client_socket.send(pos_data.encode())
            
            # Send the current measurement
            plot_data = f"data:{self.detrended_data[-1]}"
            self.client_socket.send(plot_data.encode())
            
        except socket.error as e:
            print(f"Error sending data: {e}")
            self.client_socket.close()
        
    def clear_data(self):
        """
        Sends a clear signal to reset the plot data.
        """
        try:
            self.client_socket.send("clear".encode())
        except socket.error as e:
            print(f"Error sending clear signal: {e}")
            self.client_socket.close()

    def manual_data_box(self):
        """
        Opens a message box that prompts the user to move the stage to the next point and then take data.
        The box has two buttons: "OK" and "Cancel". The "OK" button is used to take data once the user moves the stage to the next point.
        The box is modal, meaning that the user can't interact with the parent window until the box is closed.

        Returns
        -------
        str
            The result of the message box: "OK" if the user clicked "OK", or "Cancel" if the user clicked "Cancel"
        """
        return self.open_message_box('Take Manual Data', 'Move Stage To Next Point Then Click OK To Take Data')
    
    def cleanup_data(self):
        """
        Clears all data lists to free up memory after a test run.
        """
        self.raw_pos.clear()
        self.raw_forward_data.clear()
        self.data_accuracy.clear()
        self.detrended_data = [0]
        self.results.clear()

    def cleanup_resources(self):
        """
        Cleans up resources and resets data.
        """
        # Clear all data
        self.cleanup_data()

        # Force garbage collection
        gc.collect()
