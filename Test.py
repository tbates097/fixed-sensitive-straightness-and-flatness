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

    def __init__(self, axis, step_size, travel, units, test_type, st_serial, comments, stage, op, text_widget, window, **kwargs):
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

        self.text_logger = TextLogger(text_widget)
        sys.stdout = self.text_logger
        
    def setup_test(self, reenable_run_button):
        """
        Setup the test parameters and start the test.

        This function creates lists to store the positions and data, and
        initializes the results dictionary. It also sets the dwell time
        and number of points to test. Finally, it calls the read_data
        function to start the test.
        """
        self.reenable_run_button = reenable_run_button
        self.steps = []  # Create list of positions
        self.raw_pos = []
        self.raw_forward_data = []
        self.data_accuracy = []
        self.results = {}  # Create Dictionary for averages and relative positions
        self.dwell = 2  # Dwell time in seconds
        self.num_points = int((self.travel / self.step_size) + 1)  # Number of points to test

        # Create list of positions
        self.steps = [round(-self.travel + i * self.step_size, 2) for i in range(self.num_points)]

        # Initialize the serial communication
        self.read_data = serial_com(self.dwell, self.text_widget, units=self.units)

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
            self.connect_to_server()
            
            # Set the rounding decimal based on the units
            if self.units == 'mm':
                self.rounding = 0
            else:
                self.rounding = 4
            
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
            
            self.current_date = datetime.now().strftime("%Y-%m-%d")
            self.current_time = datetime.now().strftime("%H:%M:%S")
            data_file = data_and_cal(self.test_type, self.st_serial, self.current_date, self.current_time, self.axis, self.stage, self.step_size, self.raw_pos, self.units, self.op, forward_data=self.raw_forward_data)
            data_file.basic_data_file()

            pdf_file = aerotech_PDF(self.test_type, self.st_serial, self.current_date, self.current_time, self.axis, self.stage, self.step_size, self.raw_pos, self.units, self.comments, self.travel, self.op, forward=self.detrended_data, pk_pk=self.peak_to_peak)
            pdf_file.planar_pdf()

            self.reenable_run_button()
            messagebox.showinfo(
                'Test Complete',
                rf'Test complete. Results saved to O:\MA Planar Flatness Test\{self.st_serial}'
            )
        else:
            return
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
        
        Records the data from the serial device and detrends it. The
        detrended data is then used to calculate the accuracy of the
        data. The accuracy is then displayed on the GUI.
        """
        # Append the new reading
        self.raw_forward_data.append(data)

        # Detrend the data
        detrended_data = self.detrend_data(self.raw_forward_data)
        
        # Debug prints
        print("\nSending to UI:")
        print(f"Raw positions: {self.raw_pos}")
        print(f"Detrended data: {detrended_data}")
        
        # Update plot data and feedback - send complete datasets
        plot_data = f"data:{','.join(map(str, detrended_data))}"  # Removed space after colon
        datafbk = f"feedback:{','.join(map(str, self.raw_pos))}"  # Removed space after colon

        # Send the data to the UI thread
        self.send_data(datafbk, plot_data)
    
        # Calculate accuracy based on detrended data
        self.data_accuracy.append(self.calculate_accuracy(detrended_data))
    
        # Calculate and display the peak-to-peak value of the detrended data
        self.peak_to_peak = max(detrended_data) - min(detrended_data)
        self.accuracy = str(round(self.peak_to_peak, 4))
    
        # Display accuracy results
        self.display_results(f'{self.accuracy}')
    
    def detrend_data(self, data, is_final=False):
        """
        Detrends the data by removing a linear trend and centers about zero.
        
        For live updates (is_final=False):
        - Uses a simple two-point line between first and current point
        - Shows relative deviation from this line
        - Centers the deviations about zero
        
        For final calculation (is_final=True):
        - Performs proper polynomial fit using all points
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
            # Final calculation - use proper polynomial fit
            print("\nFinal Detrending Calculation:")
            print(f"Number of points: {len(data)}")
            print(f"Positions: {x}")
            print(f"Raw data: {data}")

            # Convert data to numpy arrays for better handling
            x_array = np.array(x)
            y_array = np.array(data)

            # Fit a line to the data
            coefficients = np.polyfit(x_array, y_array, 1)
            slope = coefficients[0]
            intercept = coefficients[1]
            
            print(f"Fitted line: y = {slope:.6f}x + {intercept:.6f}")
            
            # Calculate and remove trend
            trend = slope * x_array + intercept
            detrended = y_array - trend
            
            # Center about zero
            mean_value = np.mean(detrended)
            self.detrended_data = list(detrended - mean_value)
            
            # Calculate final statistics
            min_val = min(self.detrended_data)
            max_val = max(self.detrended_data)
            self.peak_to_peak = max_val - min_val
            print(f"Final peak to peak: {self.peak_to_peak:.6f}")
            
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

    def calculate_accuracy(self, data):
        """
        Calculates the accuracy metric for a data set.

        The accuracy metric is the peak-to-peak (max - min) of the data set.

        Parameters
        ----------
        data : list
            The data for which to calculate the accuracy metric

        Returns
        -------
        float
            The accuracy metric of the data set
        """
        # Calculate peak-to-peak as max - min for the accuracy metric
        data_min, data_max = min(data), max(data)
        return data_max - data_min
    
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


    def send_data(self, x, y):
        """
        Sends x and y data to the server via an established socket connection.

        Parameters
        ----------
        x : float or int
            The x-coordinate data to send.
        y : float or int
            The y-coordinate data to send.

        Notes
        -----
        The function encodes the data as a UTF-8 string in the format "x,y\n" before sending.
        If there is a socket error, the client socket will be closed and set to None.
        A 2-second delay is added after sending the data.
        """
        # Format the message with x and y values and encode it
        message = f"{x},{y}\n".encode('utf-8')
        
        try:
            # Attempt to send the encoded message through the socket
            self.client_socket.sendall(message)
        except socket.error as e:
            # Handle any socket errors that occur during send
            print(f"Failed to send data: {e}")
            # Close the client socket and reset it on error
            self.client_socket.close()
            self.client_socket = None
        
        # Delay to ensure data is sent in intervals
        time.sleep(2)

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
        Clears the data lists to free up memory after a test run.

        The lists that are cleared are the raw data lists, the forward and reverse data lists, and the accuracy lists.
        """
        self.Xdir.clear()
        self.Ydir.clear()
        self.raw_for_pos.clear()
        self.raw_rev_pos.clear()
        self.for_pos_fbk.clear()
        self.rev_pos_fbk.clear()
        self.forward_X.clear()
        self.forward_Y.clear()
        self.reverse_X.clear()
        self.reverse_Y.clear()
        self.for_rev_X.clear()
        self.for_rev_Y.clear()
        self.data_accuracy_X.clear()
        self.data_accuracy_Y.clear()

        #print("Data lists cleared to free up memory.")
        
        
    def cleanup_resources(self):
        """
        Cleans up resources such as threads, connections, and resets global states.

        This function is called at the end of a test run to free up memory and
        ensure that any resources are properly cleaned up.
        """
        # Clean up threads
        if self.plot_thread and self.plot_thread.is_alive():
            try:
                self.plot_thread.join(timeout=1)
            except RuntimeError:
                pass
        self.plot_thread = None

        # Clean up connections
        if self.client_socket:
            self.client_socket.close()
        self.client_socket = None

        # Reset global states
        self.Xdir.clear()
        self.Ydir.clear()
        self.raw_for_pos.clear()
        self.raw_rev_pos.clear()
        self.for_pos_fbk.clear()
        self.rev_pos_fbk.clear()
        self.forward_X.clear()
        self.forward_Y.clear()
        self.reverse_X.clear()
        self.reverse_Y.clear()
        self.for_rev_X.clear()
        self.for_rev_Y.clear()
        self.data_accuracy_X.clear()
        self.data_accuracy_Y.clear()

        # Force garbage collection to free up memory
        gc.collect()  
        #print("Garbage collection completed.")
