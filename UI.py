# -*- coding: utf-8 -*-
"""
Created on Tue Sep 24 13:09:21 2024

@author: TBates
"""

import os
import sys
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox,font
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.animation import FuncAnimation
import threading
import automation1 as a1
import socket
import gc
import time
import json
import ctypes
import queue

from Test import straightness_flatness

sys.path.append(r"K:\10. Released Software\Systems Manufacturing Support\Shared")
#sys.path.append(r"C:\Users\tbates\Python\shared")
from Logger import TextLogger

rawforward = []

plot_mean = 0

clientsocket = None
# Initialize global variables and states
# Create separate queues for forward and reverse data
forward_queue = queue.Queue(maxsize=2)
# Global lists to accumulate data
forwarddata = []
feedback = []
forward = []
clientsocket = None
plot_thread = None
server_ready_event = threading.Event()
test_thread = None
server_thread = None
controller = None
is_plot_running = False  # Ensure this is defined globally
ani = None
# Initialize plot line objects as None
forward_line = None
reverse_line = None
server_running = True  # Add a global flag to control server loop

# JSON file path to store user inputs
USER_DATA_FILE = os.path.join(os.getcwd(), "user_data.json")

def save_user_inputs(data):
    """
    Save user inputs to a JSON file.

    Args:
        data (dict): Dictionary containing user inputs.
    """
    # Open the file in write mode
    with open(USER_DATA_FILE, 'w') as f:
        # Dump the data to the file as a JSON
        json.dump(data, f)

def load_user_inputs():
    """
    Load user inputs from a JSON file.

    This function reads the contents of the user data JSON file and returns it as a dictionary.
    If the file does not exist, an empty dictionary is returned.

    Returns:
        dict: A dictionary containing user inputs.
    """
    if os.path.exists(USER_DATA_FILE):
        with open(USER_DATA_FILE, 'r') as f:
            return json.load(f)
    return {}

def UI():

    """
    Initializes the user interface for the Straightness and Flatness Testing application.

    This function sets up a Tkinter window with various input fields, buttons, and frames
    for user interaction. It configures the window dimensions, loads stored user inputs,
    and defines the layout for the UI elements. The UI allows users to input test parameters,
    select test types, and execute calibration tests.

    Global Variables:
    ani, ani1, ani2 : Animations for live plotting.
    window          : The main Tkinter window.
    ax              : Matplotlib axis for plotting.
    queue           : Queue for managing data flow.

    The function also attaches various event handlers for UI interactions and manages
    server communication for data handling during tests.
    """

    global ani,ani1,ani2, window, ax, queue
    
    # Load stored user inputs
    stored_data = load_user_inputs()
    
    # Initialize Tkinter window
    window = tk.Tk()
    window.title("Straightness and Flatness Testing")
    window.resizable(True, False)  # This code helps to disable windows from resizing

    # Get screen width and height, including taskbar
    screen_width = ctypes.windll.user32.GetSystemMetrics(0)  # Full screen width
    screen_height = ctypes.windll.user32.GetSystemMetrics(1)  # Full screen height
    
    # Get the usable work area size (excluding taskbar)
    usable_width = ctypes.windll.user32.GetSystemMetrics(78)  # Width excluding taskbar
    usable_height = ctypes.windll.user32.GetSystemMetrics(79)  # Height excluding taskbar
    
    # Set desired window size
    window_height = 1000
    window_width = 1900
    
    # Ensure the window size does not exceed usable screen dimensions
    window_width = min(window_width, usable_width)
    window_height = min(window_height, usable_height)
    
    # Center the window on the screen
    x_cordinate = 0
    y_cordinate = 0
    
    # Set window size and position
    window.geometry(f"{window_width}x{window_height}+{x_cordinate}+{y_cordinate}")
    
    # Configure the main window with a 2x2 grid layout to place three frames
    window.grid_rowconfigure(0, weight=1)
    window.grid_rowconfigure(1, weight=1)
    window.grid_columnconfigure(0, weight=0)
    window.grid_columnconfigure(1, weight=1)
    
    input_frame_width = 600
    input_frame_height = 800
    
    input_frame = tk.Frame(master=window, width=input_frame_width, height=input_frame_height)
    input_frame.grid(row=0, column=0, sticky='nsew')
    input_frame.grid_propagate(False)
    
    # Configure columns and rows
    input_frame.columnconfigure([0, 1, 2], weight=1, minsize=700 / 4, uniform='column')
    input_frame.rowconfigure([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14], weight=1, minsize=1)

    # Define row indices
    input_frame.h1_row = 0
    input_frame.test_row = 1
    input_frame.h2_row = 2
    input_frame.axis_row = 3
    input_frame.travel_row = 4
    input_frame.step_row = 5
    input_frame.units_row = 6
    input_frame.h3_row = 7
    input_frame.job_row = 8
    input_frame.stage_row = 9
    input_frame.op_row = 10
    input_frame.comm_row = 11
    input_frame.h4_row = 12
    input_frame.run_row = 13
    input_frame.out_row = 14

    input_frame.rowconfigure(input_frame.out_row, minsize=4)

    # Create horizontal separators
    ttk.Separator(master=input_frame, orient='horizontal').grid(row=input_frame.h1_row, column=0, columnspan=3, sticky='ew')
    ttk.Separator(master=input_frame, orient='horizontal').grid(row=input_frame.h2_row, column=0, columnspan=3, sticky='ew')
    ttk.Separator(master=input_frame, orient='horizontal').grid(row=input_frame.h3_row, column=0, columnspan=3, sticky='ew')
    ttk.Separator(master=input_frame, orient='horizontal').grid(row=input_frame.h4_row, column=0, columnspan=3, sticky='ew')

    # Adjust column weights so the vertical separator aligns correctly
    input_frame.columnconfigure(1, weight=1)
    input_frame.columnconfigure(2, weight=1)
    
    # Add the vertical separator to the frame
    #ttk.Separator(master=window, orient='vertical').grid(row=0, column=1, rowspan=2, sticky='nsew', pady=(4, 0))
    
    
    # Load stored data or set defaults
    axis_value = stored_data.get("axis_name", "X")
    travel_value = stored_data.get("travel", 360)
    step_value = stored_data.get("step_size", 15)
    st_serial_value = stored_data.get("stage_serial_number", '"Stage Serial Number"')
    op_value = stored_data.get("operator", '"Your Initials"')
    stage_value = stored_data.get("part_number", '"Part Number"')
    comm_value = stored_data.get("comments", "")
    
    '''
    # TEXT WIDGET FRAME
    '''
    
    # Create the frame without fixed width and height
    text_frame = tk.Frame(master=window)
    text_frame.grid(row=1, column=0, sticky='nsew', padx=5, pady=5)
    text_frame.grid_propagate(True)  # Allow frame to resize based on content
    
    # Configure the grid in text_frame_tab3
    text_frame.grid_rowconfigure(0, weight=1)  # Allow row 0 to expand
    text_frame.grid_columnconfigure(0, weight=1)  # Allow column 0 (Text widget) to expand
    text_frame.grid_columnconfigure(1, weight=0)  # Keep column 1 (Scrollbar) at a fixed size

    # Create the Text widget
    txt_outStr = tk.Text(master=text_frame, state=tk.DISABLED, height=10, fg='white', bg='black')

    # Create the Scrollbar widget
    outStr_scroll = tk.Scrollbar(master=text_frame, orient=tk.VERTICAL)

    # Link the Scrollbar to the Text widget
    txt_outStr.configure(yscrollcommand=outStr_scroll.set)
    outStr_scroll.config(command=txt_outStr.yview)

    # Place the widgets using grid
    txt_outStr.grid(row=0, column=0, sticky='nsew')
    outStr_scroll.grid(row=0, column=1, sticky='ns')
    
    # Initialize the text logger
    text_logger = TextLogger(txt_outStr)
    
    def start_test():
        """
        Starts the rotary calibration test. This function clears previous data, 
        disables the run button, starts the server, initializes the plot, and 
        checks server readiness without blocking the GUI.
        """
        global rawforward, forwarddata, test_thread

        # Clear previous test data
        rawforward = []
        forwarddata = []

        # Disable the Run button to prevent multiple test starts
        btn_run.config(state=tk.DISABLED)

        # Start the server to handle data communication
        start_server()

        # Ensure the plot is initialized only once
        global is_plot_running
        if not is_plot_running:
            is_plot_running = True
            # Start the live plot in the main thread
            live_plot()

        # Check server readiness and start test thread if ready, non-blocking
        window.after(100, check_server_ready)
    
    def check_server_ready():
        """
        Checks if the server is ready without blocking the GUI.
        If the server is ready, starts the test thread.
        This function is called after starting the server and is non-blocking.
        It continuously checks the server readiness event until it is set.
        """
        # Check if the server is ready
        if server_ready_event.is_set():
            # Start the test thread if the server is ready
            start_test_thread()
        else:
            # Re-check after 100ms
            window.after(100, check_server_ready)
    
    def start_test_thread():
        """
        Starts the test thread for running the rotary calibration test.
        
        This function is called once the server is ready and the live plot is initialized.
        It starts a new thread to run the test, allowing the GUI to remain responsive.
        The test thread is set as a daemon, allowing it to exit cleanly when the main
        thread exits.
        """
        global test_thread
        test_thread = threading.Thread(target=run_test, daemon=True)
        test_thread.start()
        #print('Test Thread Started')
    
    def start_plot_thread():
        """
        Start a separate thread for handling live plot updates.

        This function ensures that only one plot thread is running at a time
        by checking the 'is_plot_running' flag. If the plot is not currently
        running, it initializes and starts a new thread with the target function
        'live_plot'. The thread is set as a daemon to ensure it does not block
        program exit.
        """
        global plot_thread, is_plot_running
        
        # Check if the plot is already running
        if not is_plot_running:
            # Set the flag to indicate plot is running
            is_plot_running = True
            # Create and start a new thread for live plotting
            plot_thread = threading.Thread(target=live_plot, daemon=True)
            plot_thread.start()
    
    def live_plot():
        """
        Function to handle live plotting. Sets up the plot, initializes the animation, and manages updates from a queue.

        The live plot is updated from a queue that is populated with data from the server thread. The plot is updated every 1000ms.
        """
        global ani, forward_line, reverse_line, canvas, fig, ax
    
        # Debug: Log plot initialization
        #print("Initializing live plot...")
    
        # Define font settings
        label_font = {'family': 'serif', 'weight': 'normal', 'size': 14}
        title_font = {'family': 'serif', 'weight': 'bold', 'size': 16}
        tick_font = {'size': 12, 'weight': 'normal'}
        label_color = 'darkred'  # Define color separately
    
        # Create a new figure and axis for the plot
        fig, ax = plt.subplots()
        ax.set_facecolor("white")
        ax.set_xlabel("Position", fontdict=label_font, color=label_color)
        ax.set_ylabel(f"{test_type}", fontdict=label_font, color=label_color)
        ax.set_title(f"{test_type}", fontdict=title_font)
    
        # Initialize the line objects for forward and reverse data
        forward_line, = ax.plot([], [], 'b-o', label='Forward')
    
        # Set font size for tick labels
        ax.tick_params(axis='both', which='major', labelsize=tick_font['size'])
        
        # PLOT FRAMES
        plot_frame_width = 700
        plot_frame_height = 600
    
        # Remove width and height, and grid_propagate(False)
        plot_frame = tk.Frame(master=window, width=plot_frame_width, height=plot_frame_height)
        plot_frame.grid(row=0, column=1, columnspan=2, sticky='nsew')
        plot_frame.grid_propagate(False)
        
        # Configure the frames to expand
        plot_frame.grid_rowconfigure(0, weight=1)
        plot_frame.grid_columnconfigure(0, weight=1)
        
        # Create a new canvas for the plot and add it to the Tkinter widget
        canvas = FigureCanvasTkAgg(fig, master=plot_frame)
        canvas.get_tk_widget().grid(row=0, column=0, padx=0, pady=(10, 0), sticky='nsew')
        ax.grid(False)
    
        # Add legend
        ax.legend(loc='upper right', prop={'size': 10})
    
        def update_plot(frame):
            """
            Update function for the animation. Fetches data from the queues and updates the plot.

            This function is called by the FuncAnimation for each frame update. It fetches data from the forward_queue
            and updates the plot. If both feedback and data queues have data, the plot is updated with the new data.
            """
            # Debug: Log update calls
            #print("Updating plot...")
    
            while not forward_queue.empty():
                feedback, data = forward_queue.get()
                if feedback and data:  # Ensure both lists have data
                    # Update the line objects with the new data
                    forward_line.set_data(feedback, data)
    
                    # Update the plot limits and redraw the plot
                    ax.relim()
                    ax.autoscale_view()
                    canvas.draw()
    
        # Initialize the animation and keep it in the global scope
        ani = FuncAnimation(fig, update_plot, interval=1000)
        #print("Animation initialized.")
    
        def on_close(event):
            """
            Cleanup function to run when closing the plot.

            This function is called when the plot is closed. It stops the animation event source, closes the plot figure,
            sets the flag to indicate the plot is no longer running, stops the server, and cleans up resources.
            """
            global is_plot_running, ani
            #print("Plot window closed, cleaning up...")
            if ani is not None:  # Check if ani is initialized
                ani.event_source.stop()
            plt.close(fig)
            is_plot_running = False
            stop_server()  # Stop the server when the plot is closed
            cleanup_resources()  # Cleanup resources
    
        # Connect the close event after creating the plot
        fig.canvas.mpl_connect('close_event', on_close)
        #print("Plot ready and event handler attached.")
    
    def start_server():
        """
        Starts a server socket to listen for incoming connections and handles data received from clients.

        Server is listening for incoming connections on localhost at port 1234. When a client connects, the server
        starts a new thread to handle the client. The client data is processed and categorized into forward or reverse
        data. If both forward and reverse data have been updated, the data is added to the forward queue for the
        plotting thread to process.
        """
        global clientsocket, server_thread, server_running
        
        # Ensure previous server is stopped
        if server_running:
            stop_server()  # Stop the server if it is still running
    
        server_running = True  # Reset the flag
            
        def handle_client(clientsocket):
            """
            Handles incoming data from the client socket and categorizes it into forward or reverse data.
            """
            global feedback, forward
            
            while True:
                try:
                    data = clientsocket.recv(1024)
                    if not data:
                        #print("No data received, breaking out of the loop.")  # Debug statement
                        break
                    
                    data = data.decode('utf-8').split(',')
                    
                    # Flags to indicate readiness of both data lists
                    feedback_ready = False
                    data_ready = False
        
                    # Process each item in the received data
                    for item in data:
                        if "feedback" in item:
                            forward_fbk = item.split(":")[1].strip()
                            x = float(forward_fbk)
                            feedback.append(x)
                            feedback_ready = True  # Set flag to indicate feedback has updated
        
                        elif "data" in item:
                            forward_data = item.split(":")[1].strip()
                            y = float(forward_data)
                            forward.append(y)
                            data_ready = True  # Set flag to indicate data has updated
                        
                        elif 'clear' in item:
                            # Reset data
                            rawforward.clear()
                            feedback.clear()
                            forward.clear()
        
                    # Only enqueue if both feedback and forward data have updated
                    if feedback_ready and data_ready:
                        forward_queue.put((feedback.copy(), forward.copy()))
        
                except socket.error as e:
                    print(f"Socket error: {e}")
                    break
                except Exception as e:
                    print(f"Error: {e}")
                    break
        
            clientsocket.close()
        
        def server_loop():
            """
            Main server loop to accept new client connections.

            This function is responsible for listening for and accepting new client connections. It also starts a new
            thread to handle the communication with the client.
            """
            global server_running
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                # Bind the server to the address and port
                s.bind((socket.gethostname(), 1234))
                # Start listening on the server
                s.listen(5)
                # Set the event to indicate that the server is ready
                server_ready_event.set()
        
                while server_running:  # Use flag to control loop
                    try:
                        # Wait for a client to connect
                        client, address = s.accept()
                        # Start a new thread to handle the client
                        client_thread = threading.Thread(target=handle_client, args=(client,))
                        client_thread.daemon = True
                        client_thread.start()
                    except socket.error as e:
                        print(f"Server socket error: {e}")
                        break
                    except Exception as e:
                        print(f"Error in server loop: {e}")
                        break
            except socket.error as e:
                print(f"Server startup error: {e}")
            finally:
                s.close()
                print("Server socket closed.")
        
        # Start the server in a separate thread
        server_thread = threading.Thread(target=server_loop, daemon=True)
        server_thread.start()
    
        # Wait a short time to ensure the server is up and running before proceeding
        time.sleep(1)
    #print("Server initialization complete.")
    def stop_server():
        """
        Stops the server and closes any open client connections.

        This function is called to stop the server and close any open client connections.
        It sets a flag to stop the server loop, closes the client socket if it exists, and
        ensures the server socket is also closed properly.
        """
        global clientsocket, server_thread, server_running
    
        # Check if the server is running
        if not server_running:
            #print("Server is already stopped.")
            return
    
        # Stop the server loop
        server_running = False
    
        # Close the client socket if it exists
        if clientsocket:
            try:
                # Close the client socket
                clientsocket.shutdown(socket.SHUT_RDWR)
                clientsocket.close()
                clientsocket = None
                #print("Client socket closed.")
            except Exception as e:
                print(f"Error closing client socket: {e}")
    
        # Ensure the server socket is also closed properly
        if server_thread and server_thread.is_alive():
            # Wait for the server thread to stop
            server_thread.join(timeout=5)  # Wait up to 5 seconds for the thread to close
            #print("Server thread stopped.")
    
        # Flush output to avoid lag
        sys.stdout.flush()
        #print("Server successfully stopped.")
        
    def run_test():
        """
        Runs the rotary calibration test. Handles setup, execution, and resource cleanup.

        This function is called when the "Run Test" button is clicked. It saves the user inputs
        to a file, runs the test, and then cleans up any remaining resources.
        """
        # Save user inputs before closing
        user_data = {
            "axis_name": var_axis.get(),
            "travel": var_travel.get(),
            "step_size": var_step.get(),
            "units": units,
            "stage_serial_number": var_st_serial.get(),
            "operator": var_op.get(),
            "part_number": var_stage.get(),
            "comments": var_comm.get()
        }
        save_user_inputs(user_data)
        
        try:
            # Run the test
            test()
        finally:
            # Clean up any remaining resources
            gc.collect()
            # Re-enable the "Run Test" button
            window.after(0, btn_run.config, {'state': tk.NORMAL})

    def reenable_run_button():
        """
        Re-enables the 'Run' button in the UI.
        """
        btn_run.config(state=tk.NORMAL)
        #print("Run button re-enabled.")

    def test():
        """
        Runs the test. Handles user input, setup, execution, and resource cleanup.

        This function is called when the "Run Test" button is clicked. It saves the user inputs
        to a file, runs the test, and then cleans up any remaining resources.
        """
        def prompt_user(message):
            """
            Prompts the user to input data and returns the input string.

            This function is used to ask the user for input during the test. It displays a message
            to the user and waits for them to enter a response. The response is then returned as a
            string.

            :param message: The message to display to the user.
            :return: The input string.
            """
            text_logger.write(message)
            txt_outStr.delete(1.0, tk.END)
            return text_logger.read_input()

        def clear_text():
            """
            Clears the text box by deleting all of its contents from the first character (1.0) to the end (END).
            """
            txt_outStr.delete(1.0, tk.END)
        
        sys.stdout = text_logger
        axis = str(var_axis.get())
        step_size = float(var_step.get())
        travel = float(var_travel.get())
        st_serial = str(var_st_serial.get())
        comments = str(var_comm.get())
        stage = str(var_stage.get())
        op = str(var_op.get())
        
        global controller
        
        # Run the test
        sf_test = straightness_flatness(
            axis, step_size, travel, units, test_type, st_serial, 
            comments, stage, op, txt_outStr, window
        )
        sf_test.setup_test(reenable_run_button)  
            
        stop_server()
        cleanup_resources()
        
        return

    def cleanup_resources(rot_cal=None):
        """
        Cleans up resources such as threads, connections, and resets global states.

        This function is called after the test is finished to clean up any remaining resources.
        It stops any running threads, closes open connections, and resets global states.
        The garbage collector is also called to free up memory.
        """
        global plot_thread, test_thread, server_thread, is_plot_running, ani, canvas, fig
        is_plot_running = False
        
        # Stop the animation event source
        if ani:
            ani.event_source.stop()
            ani = None
    
        # Join and clean up the plot thread
        if plot_thread and plot_thread.is_alive():
            plot_thread.join(timeout=1)
        plot_thread = None
    
        # Join and clean up the test thread
        if test_thread and test_thread.is_alive():
            try:
                test_thread.join(timeout=1)
            except RuntimeError:
                pass
        test_thread = None
        
        # Join and clean up the server thread
        if server_thread and server_thread.is_alive():
            server_thread.join(timeout=1)
        server_thread = None
    
        # Close client socket if it exists
        if clientsocket:
            clientsocket.close()
        
        # Clean up rot_cal specific resources
        if rot_cal:
            del rot_cal
        
        # Clean up remaining resources and garbage collect
        gc.collect()
        #print("Resources cleaned up and garbage collection completed.")
    
    def import_data():
        """
        Imports data from a file and runs the straightness/flatness test.

        This function is called when the "Import Data" button is clicked. It prompts the user
        for a file path, imports the data, and then runs the test.
        """
        def prompt_user(message):
            """
            Prompts the user to input data and returns the input string.

            This function is used to ask the user for input during the test. It displays a message
            to the user and waits for them to enter a response. The response is then returned as a
            string.

            :param message: The message to display to the user.
            :return: The input string.
            """
            text_logger.write(message)
            txt_outStr.delete(1.0, tk.END)
            return text_logger.read_input()

        def clear_text():
            """
            Clears the text box by deleting all of its contents from the first character (1.0) to the end (END).
            
            This function is used to clear the text box when the "Import Data" button is clicked.
            """
            txt_outStr.delete(1.0, tk.END)
        
        sys.stdout = text_logger
        
        axis = str(var_axis.get())
        step_size = float(var_step.get())
        travel = float(var_travel.get())
        st_serial = str(var_st_serial.get())
        comments = str(var_comm.get())
        stage = str(var_stage.get())
        op = str(var_op.get())

        # Run the test
        sf_test = straightness_flatness(
            axis, step_size, travel, units, test_type, st_serial, 
            comments, stage, op, txt_outStr, window
        )
        sf_test.setup_test()  
            
        stop_server()
        cleanup_resources()
        
    def test_type_def():
        """
        Defines the test type based on the selection in the dropdown menu.

        This function is called when the user selects a new option from the dropdown menu.
        It sets the global test_type variable to either 'Flatness' or 'Straightness' based on
        the user's selection.

        Returns:
            None
        """
        global test_type
        if direction.get() == "flat":
            test_type = 'Flatness'
        elif direction.get() == "straight":
            test_type = 'Straightness'
        else:
            test_type = 'None'

    def unit_def(*args):
        """
        Defines the unit of measurement based on the user's selection.

        This function is called whenever the user selects a new option from the dropdown menu.
        It sets the global units variable to either 'mm' or 'in' based on the user's selection.

        Returns:
            None
        """
        global units
        
        if unit_var.get() == "\u03BCm":
            units = 'mm'
        elif unit_var.get() == "in":
            units = 'in'
        else:
            units = 'None'

# =============================================================================
#     def open_Plot():
#         sys.stdout = TextLogger(txt_outStr)
# 
#         axis = var_axis.get()
# 
#         start_path = ('O:/')
#         folder_path = next((os.path.join(root, dir_name) for root, dirs, _ in os.walk(start_path) for dir_name in dirs if str(sys_serial[0:6]) in dir_name), None)
#         pdf_file_path = folder_path + '/Customer Files/Plots'
#         #print(pdf_file_path)
# 
#         if os.path.exists(pdf_file_path):
#             try:
#                 output_file = str(sys_serial + '-' + axis + "_Accuracy.pdf")
#                 pdf = pdf_file_path + '/' + output_file
#                 os.startfile(pdf)
#             except:
#                 pass
#             try:
#                 output_file = str(sys_serial + '-' + axis + "_Verification.pdf")
#                 pdf = pdf_file_path + '/' + output_file
#                 os.startfile(pdf)
#             except:
#                 pass
#         else:
#             print(f"File '{pdf_file_path}' does not exist.")
# =============================================================================
    
    # Rotary Calibration Tab UI Elements

    # Test Type Selection
    lbl_test = tk.Label(master=input_frame, text="Select Test Type:")
    lbl_test.grid(row=input_frame.test_row, column=0, padx=5, pady=5)
    
    direction = tk.StringVar(value=0)
    flat = tk.Radiobutton(master=input_frame, text="Flatness", variable=direction, value="flat", command=test_type_def)
    flat.grid(row=input_frame.test_row, column=1, padx=5, pady=5)
    
    straight = tk.Radiobutton(master=input_frame, text="Straightness", variable=direction, value="straight", command=test_type_def)
    straight.grid(row=input_frame.test_row, column=2, padx=5, pady=5)
    
    # Axis Name Input
    lbl_axis = tk.Label(master=input_frame, text="Axis Name", width=25, height=1)
    lbl_axis.grid(row=input_frame.axis_row, column=0, padx=5, pady=5)
    
    var_axis = tk.StringVar(value=axis_value)
    ent_axis = tk.Entry(master=input_frame, textvariable=var_axis, width=25)
    ent_axis.grid(row=input_frame.axis_row, column=1, padx=5, pady=5)
    
    # Total Travel Input
    lbl_travel = tk.Label(master=input_frame, text="Total Travel", width=25, height=1)
    lbl_travel.grid(row=input_frame.travel_row, column=0, padx=5, pady=5)
    
    var_travel = tk.DoubleVar(value=travel_value)
    ent_travel = tk.Entry(master=input_frame, textvariable=var_travel, width=25)
    ent_travel.grid(row=input_frame.travel_row, column=1, padx=5, pady=5)
    
    # Step Size Input
    lbl_step_size = tk.Label(master=input_frame, text="Step Size", width=25, height=1)
    lbl_step_size.grid(row=input_frame.step_row, column=0, padx=5, pady=5)
    
    var_step = tk.DoubleVar(value=step_value)
    ent_step_size = tk.Entry(master=input_frame, textvariable=var_step, width=25)
    ent_step_size.grid(row=input_frame.step_row, column=1, padx=5, pady=5)
    
    # Units Selection
    lbl_units = tk.Label(master=input_frame, text = "Indicator Units:")
    lbl_units.grid(row=input_frame.units_row, column=0, padx=5, pady=5)
    
    unit_var = tk.StringVar(value='\u03bCm')
    unit_var.trace_add('write', unit_def)
    unit_options = ["\u03BCm", "in"]
    unit_menu = ttk.OptionMenu(input_frame, unit_var, *unit_options)
    unit_menu.grid(row=input_frame.units_row, column=1, padx=5, pady=5)
    
    # Stage Serial Number Input
    lbl_st_serial = tk.Label(master=input_frame, text="Stage Serial Number", width=25, height=1)
    lbl_st_serial.grid(row=input_frame.job_row, column=0, padx=5, pady=5)
    
    var_st_serial = tk.StringVar(value=st_serial_value)
    ent_st_serial = tk.Entry(master=input_frame, textvariable=var_st_serial, width=25)
    ent_st_serial.grid(row=input_frame.job_row, column=1, columnspan=3, padx=5, pady=5)
    
    # Operator Input
    lbl_op = tk.Label(master=input_frame, text="Operator", width=25, height=1)
    lbl_op.grid(row=input_frame.op_row, column=0, padx=5, pady=5)
    
    var_op = tk.StringVar(value=op_value)
    ent_op = tk.Entry(master=input_frame, textvariable=var_op, width=25)
    ent_op.grid(row=input_frame.op_row, column=1, columnspan=3, padx=5, pady=5)
    
    # Stage Part Number Input
    lbl_stage = tk.Label(master=input_frame, text="Stage Part Number", width=25, height=1)
    lbl_stage.grid(row=input_frame.stage_row, column=0, padx=5, pady=5)
    
    var_stage = tk.StringVar(value=stage_value)
    ent_stage = tk.Entry(master=input_frame, textvariable=var_stage, width=25)
    ent_stage.grid(row=input_frame.stage_row, column=1, columnspan=3, padx=5, pady=5)
    
    # Comments Input
    lbl_comments = tk.Label(master=input_frame, text="Comments", width=25, height=1)
    lbl_comments.grid(row=input_frame.comm_row, column=0, padx=5, pady=5)
    
    var_comm = tk.StringVar(value=comm_value)
    ent_comments = tk.Entry(master=input_frame, textvariable=var_comm, width=25)
    ent_comments.grid(row=input_frame.comm_row, column=1, columnspan=3, padx=5, pady=5)
    
    # Import Data Button
    btn_import = tk.Button(master=input_frame, text="Import Data", width=30, height=1, command=import_data)
    btn_import.grid(row=input_frame.run_row, column=1, padx=5, pady=5)
    
    lbl_import_rot = tk.Label(master=input_frame, text='', anchor='w')
    lbl_import_rot.grid(row=input_frame.run_row, column=1, padx=5, pady=5, columnspan=3)
    
    # Run and Open Plot Buttons
    btn_run = tk.Button(master=input_frame, text="Run", width=25, height=1, command=start_test)
    btn_run.grid(row=input_frame.run_row, column=0, padx=5, pady=5)
    
# =============================================================================
#     btn_open = tk.Button(master=input_frame, text="Open Plot", width=25, height=1, command=open_Plot)
#     btn_open.grid(row=input_frame.run_row, column=2, padx=5, pady=5)
# =============================================================================
    
    def on_closing():
        """
        Called when the window is closed. Saves the current values of the inputs
        and cleans up any resources.
        """
        global window_open
        window_open = False  # Set the flag to indicate that the window is closing
        
        try:
            # Save the user inputs to a file
            user_data = {
                "axis_name": var_axis.get(),
                "travel": var_travel.get(),
                "step_size": var_step.get(),
                "units": units.get(),
                "stage_serial_number": var_st_serial.get(),
                "operator": var_op.get(),
                "part_number": var_stage.get(),
                "comments": var_comm.get()
            }
            save_user_inputs(user_data)
        except Exception as e:
            print(f"An error occurred: {e}")  # Handle any exceptions
        finally:
            # Perform any cleanup tasks here
            window.destroy()  # Close the main window
            window_open = False
    
    # Bind the closing protocol
    window.protocol("WM_DELETE_WINDOW", on_closing)

    
    window.mainloop()
    
if __name__ == "__main__":
    UI()