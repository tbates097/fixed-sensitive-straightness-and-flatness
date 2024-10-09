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
from PlanarDLTest import Planar_DL
from Logger import TextLogger
import socket
import gc
import time
import json
import ctypes
import queue

rawforward = []
rawreverse = []

plot_mean = 0

clientsocket = None
# Initialize global variables and states
# Create separate queues for forward and reverse data
forward_queue = queue.Queue()
reverse_queue = queue.Queue()
# Global lists to accumulate data
forwarddata = []
reversedata = []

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
    """Save user inputs to a JSON file."""
    with open(USER_DATA_FILE, 'w') as f:
        json.dump(data, f)

def load_user_inputs():
    """Load user inputs from a JSON file."""
    if os.path.exists(USER_DATA_FILE):
        with open(USER_DATA_FILE, 'r') as f:
            return json.load(f)
    return {}

def UI():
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
    
    input_frame_width = 400
    input_frame_height = 800
    
    input_frame = tk.Frame(master=window, width=input_frame_width, height=input_frame_height)
    input_frame.grid(row=0, column=0, sticky='nsew')
    input_frame.grid_propagate(False)
    
    # Configure columns and rows
    input_frame.columnconfigure([0, 1, 2, 3], weight=1, minsize=700 / 4, uniform='column')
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
    ttk.Separator(master=input_frame, orient='horizontal').grid(row=input_frame.h1_row, column=0, columnspan=4, sticky='ew')
    ttk.Separator(master=input_frame, orient='horizontal').grid(row=input_frame.h2_row, column=0, columnspan=4, sticky='ew')
    ttk.Separator(master=input_frame, orient='horizontal').grid(row=input_frame.h3_row, column=0, columnspan=4, sticky='ew')
    ttk.Separator(master=input_frame, orient='horizontal').grid(row=input_frame.h4_row, column=0, columnspan=4, sticky='ew')

    # Adjust column weights so the vertical separator aligns correctly
    input_frame.columnconfigure(3, weight=1)
    input_frame.columnconfigure(4, weight=1)
    
    # Add the vertical separator to the frame
    ttk.Separator(master=window, orient='vertical').grid(row=input_frame.h1_row, column=4, rowspan=14, sticky='nsw', pady=(4, 0))
    # Add the vertical separator to the frame
    ttk.Separator(master=window, orient='vertical').grid(row=input_frame.h1_row, column=4, rowspan=14, sticky='nsw', pady=(7, 0))
    
    # Load stored data or set defaults
    axis_value = stored_data.get("axis_name", "X")
    travel_value = stored_data.get("travel", 360)
    step_value = stored_data.get("step_size", 15)
    st_serial_value = stored_data.get("stage_serial_number", '"Stage Serial Number"')
    op_value = stored_data.get("operator", '"Your Initials"')
    stage_value = stored_data.get("part_number", '"Part Number"')
    comm_value = stored_data.get("comments", "")
    
    
    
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
        Starts the rotary calibration test. Initializes required data and disables the run button.
        """
        global rawforward, rawreverse, forwarddata, reversedata, test_thread
    
        # Clear data
        rawforward, rawreverse = [], []
        forwarddata, reversedata = [], []
    
        # Disable the Run button during the test
        btn_run.config(state=tk.DISABLED)
        
        start_server()
    
        # Ensure the plot is initialized only once
        global is_plot_running
        if not is_plot_running:
            is_plot_running = True
            # Start the plot in the main thread
            live_plot()
            
        # Check server readiness without blocking the GUI
        window.after(100, check_server_ready)
    
    def check_server_ready():
        """
        Checks if the server is ready without blocking the GUI.
        If the server is ready, starts the test thread.
        """
        if server_ready_event.is_set():
            # Start the test thread if the server is ready
            start_test_thread()
        else:
            # Re-check after 100ms
            window.after(100, check_server_ready)
    
    def start_test_thread():
        """
        Starts the test thread for running the rotary calibration test.
        """
        global test_thread
        test_thread = threading.Thread(target=run_test, daemon=True)
        test_thread.start()
        #print('Test Thread Started')
    
    def start_plot_thread():
        """
        Starts a thread for handling live plot updates. Ensures that only one plot thread is running at a time.
        """
        global plot_thread, is_plot_running
        if not is_plot_running:
            is_plot_running = True
            plot_thread = threading.Thread(target=live_plot, daemon=True)
            plot_thread.start()      
    
    def live_plot():
        """
        Function to handle live plotting. Sets up the plot, initializes the animation, and manages updates from a queue.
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
        ax.set_ylabel("Accuracy", fontdict=label_font, color=label_color)
        ax.set_title("Live Plot of Position vs Accuracy", fontdict=title_font)
    
        # Initialize the line objects for forward and reverse data
        forward_line, = ax.plot([], [], 'b-o', label='Forward')
        reverse_line, = ax.plot([], [], 'r-x', label='Reverse')
    
        # Set font size for tick labels
        ax.tick_params(axis='both', which='major', labelsize=tick_font['size'])
    
        # Create a new canvas for the plot and add it to the Tkinter widget
        canvas = FigureCanvasTkAgg(fig, master=window)
        canvas.get_tk_widget().grid(row=0, column=4, rowspan=21, columnspan=3, padx=1, pady=(13, 0), sticky='nsew')
        ax.grid(False)
    
        # Add legend
        ax.legend(loc='upper right', prop={'size': 10})
    
        def update_plot(frame):
            """
            Update function for the animation. Fetches data from the queues and updates the plot.
            """
            # Debug: Log update calls
            #print("Updating plot...")
    
            # Get forward data from the queue
            if not forward_queue.empty():
                xforward, yforward = forward_queue.get()
                forward_line.set_data(xforward, yforward)  # Update line data
    
            # Get reverse data from the queue
            if not reverse_queue.empty():
                xreverse, yreverse = reverse_queue.get()
                reverse_line.set_data(xreverse, yreverse)  # Update line data
    
            # Set plot limits and redraw
            ax.relim()
            ax.autoscale_view()
            canvas.draw()  # Ensure the canvas is updated after each frame update
    
        # Initialize the animation and keep it in the global scope
        ani = FuncAnimation(fig, update_plot, interval=100)
        #print("Animation initialized.")
    
        def on_close(event):
            """
            Cleanup function to run when closing the plot.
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
            #print("handle_client started...")  # This should print if the function is called
            global yrawforward, yrawreverse, xforwarddata, xreversedata, yforwarddata, yreversedata
            
            while True:
                try:
                    data = clientsocket.recv(1024)
                    if not data:
                        print("No data received, breaking out of the loop.")  # Debug statement
                        break
                    #print(f"Raw data received: {data}")  # Debug statement
                    data = data.decode('utf-8').split(',')
                    forward_data = None
                    reverse_data = None
                    #print("Decoded data received:", data)
                    # Extract and categorize data as forward or reverse
                    for item in data:
                        if "forward_fbk" in item:
                            #print(f"Forward data received: {item}")  # Add this print
                            forward_fbk = item.split(":")[1].strip()
                            x = float(forward_fbk)
                            xforwarddata.append(x)
                        elif "forward_col" in item:
                            forward_data = item.split(":")[1].strip()
                            y = float(forward_data)
                            yrawforward.append(y)
                            plot_mean = np.mean(yrawforward)
                            yforwarddata = [i - plot_mean for i in yrawforward]
    
                            # Put forward data in the forward queue
                            forward_queue.put((xforwarddata.copy(), yforwarddata.copy()))  # Use .copy() to keep the current state
                            #print("Forward queue updated with:", xforwarddata, yforwarddata)
                        elif "reverse_fbk" in item:
                            reverse_fbk = item.split(":")[1].strip()
                            x = float(reverse_fbk)
                            xreversedata.append(x)
                        elif "reverse_col" in item:
                            reverse_data = item.split(":")[1].strip()
                            y = float(reverse_data)
                            yrawreverse.append(y)
                            plot_mean = np.mean(yrawreverse)
                            yreversedata = [i - plot_mean for i in yrawreverse]
    
                            # Put reverse data in the reverse queue
                            reverse_queue.put((xreversedata.copy(), yreversedata.copy()))  # Use .copy() to keep the current state
    
                        elif 'clear' in item:
                            # Reset data
                            yrawforward.clear()
                            yrawreverse.clear()
                            xforwarddata.clear()
                            xreversedata.clear()
                            yforwarddata.clear()
                            yreversedata.clear()
    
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
            """
            global server_running
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                #print("Binding server socket to address... - Metrology Test Interface")  # Debug statement
                s.bind((socket.gethostname(), 1234))
                #print("Connecting to:", socket.gethostname(), "on port 1234 - Metrology Test Interface")
                s.listen(5)  # Start listening on the server
                #print('Server is running and listening for connections... - Metrology Test Interface')  # Debug statement
        
                # Server is ready, set the event
                server_ready_event.set()
        
                while server_running:  # Use flag to control loop
                    try:
                        #print("Waiting for a client to connect... - Metrology Test Interface")  # Debug statement
                        client, address = s.accept()
                        #print(f"Accepted connection from {address} - Metrology Test Interface")  # Ensure this line prints when a client connects
                        client_thread = threading.Thread(target=handle_client, args=(client,))
                        client_thread.daemon = True
                        client_thread.start()
                        #print('handle_client Called')  # This should print if the client is connected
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
        """
        global clientsocket, server_thread, server_running
    
        #print("Attempting to stop the server...")
    
        # Check if the server is running
        if not server_running:
            #print("Server is already stopped.")
            return
    
        server_running = False  # Stop the server loop
    
        # Close the client socket if it exists
        if clientsocket:
            try:
                #print("Closing client socket...")
                clientsocket.shutdown(socket.SHUT_RDWR)
                clientsocket.close()
                clientsocket = None
                #print("Client socket closed.")
            except Exception as e:
                print(f"Error closing client socket: {e}")
    
        # Ensure the server socket is also closed properly
        if server_thread and server_thread.is_alive():
            #print("Waiting for server thread to stop...")
            server_thread.join(timeout=5)  # Wait up to 5 seconds for the thread to close
            #print("Server thread stopped.")
    
        # Flush output to avoid lag
        sys.stdout.flush()
        #print("Server successfully stopped.")
        
    def run_test():
        """
        Runs the rotary calibration test. Handles setup, execution, and resource cleanup.
        """
        # Save user inputs before closing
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
        
        try:
            test()
        finally:
            gc.collect()
            window.after(0, btn_run.config, {'state': tk.NORMAL})
     
    def test():
        def prompt_user(message):
            text_logger.write(message)
            txt_outStr.delete(1.0, tk.END)
            return text_logger.read_input()

        def clear_text():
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
        planar_test = Planar_DL(
            axis, step_size, travel, units, test_type, st_serial, 
            comments, stage, op, txt_outStr, window
        )
        planar_test.setup_test()  
            
        stop_server()
        cleanup_resources()
        
        return
    def cleanup_resources(rot_cal=None):
        """
        Cleans up resources such as threads, connections, and resets global states.
        """
        global plot_thread, test_thread, server_thread, is_plot_running, ani, canvas, fig
        is_plot_running = False
        
        if ani:
            ani.event_source.stop()
            ani = None
    
        if plot_thread and plot_thread.is_alive():
            plot_thread.join(timeout=1)
        plot_thread = None
    
        if test_thread and test_thread.is_alive():
            try:
                test_thread.join(timeout=1)
            except RuntimeError:
                pass
        test_thread = None
        
        if server_thread and server_thread.is_alive():
            server_thread.join(timeout=1)
        server_thread = None
    
        # Close client socket if it exists
        if clientsocket:
            clientsocket.close()
        
        # Clean up rot_cal specific resources
        if rot_cal:
            del rot_cal
        
        gc.collect()
        #print("Resources cleaned up and garbage collection completed.")
    
    def import_data():
        def prompt_user(message):
            text_logger.write(message)
            txt_outStr.delete(1.0, tk.END)
            return text_logger.read_input()

        def clear_text():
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
        planar_test = Planar_DL(
            axis, step_size, travel, units, test_type, st_serial, 
            comments, stage, op, txt_outStr, window
        )
        planar_test.setup_test()  
            
        stop_server()
        cleanup_resources()
        
    def test_type_def():
        global test_type
        if direction.get() == "flat":
            test_type = 'Flatness'
        elif direction.get() == "straight":
            test_type = 'Straightness'
        else:
            test_type = 'None'

    def unit_def():
        global units
    
        if units.get() == 'mm':
            units = 'mm'
        elif units.get() == 'in':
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
    
    unit_var = tk.StringVar(value = "\u03BCm")
    units = ["\u03BCm", "in"]
    unit_menu = ttk.OptionMenu(input_frame, unit_var, *units)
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
        global window_open
        window_open = False  # Set the flag to indicate that the window is closing
        
        try:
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
            
            save_user_inputs(user_data)  # Save the data to a file
        except Exception as e:
            print(f"An error occurred: {e}")  # Handle any exceptions
        try:
            # Perform any cleanup tasks here
            window.destroy()  # Close the main window
            window_open = False
        except RuntimeError:
            return
    
    # Bind the closing protocol
    window.protocol("WM_DELETE_WINDOW", on_closing)

    
    window.mainloop()
    
if __name__ == "__main__":
    UI()