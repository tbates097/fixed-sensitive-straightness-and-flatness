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

# Define Automation1 Studio-inspired color palette
BACKGROUND = "#F0F0F0"  # Light gray background
WHITE = "#FFFFFF"  # Pure white for input fields
BLUE_PRIMARY = "#0078D4"  # Aerotech blue
BLUE_HOVER = "#106EBE"  # Slightly darker blue for hover
BLUE_ACTIVE = "#005A9E"  # Darker blue for clicking
TEXT_PRIMARY = "#252423"  # Darker gray for primary text
TEXT_SECONDARY = "#484644"  # Medium gray for secondary text
BORDER = "#E1E1E1"  # Light border color
DISABLED_BG = "#F3F2F1"  # Slightly darker than background for disabled
DISABLED_FG = "#A19F9D"  # Muted text for disabled elements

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
USER_DATA_FILE = os.path.join(r"C:\Users\mechassy\Documents", "user_data.json")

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
    
    # Initialize Tkinter window with Automation1 styling
    window = tk.Tk()
    window.title("Straightness and Flatness Testing")
    window.configure(bg=BACKGROUND)
    
    # Create and configure style
    style = ttk.Style()
    style.theme_use('clam')
    
    # Configure modern styles for ttk widgets
    style.configure('TButton', 
                   padding=10, 
                   font=('Segoe UI', 10),
                   background=BLUE_PRIMARY,
                   foreground=WHITE)
    
    style.configure('TLabel',
                   font=('Segoe UI', 10),
                   background=BACKGROUND,
                   foreground=TEXT_PRIMARY)
    
    style.configure('TEntry',
                   padding=5,
                   font=('Segoe UI', 10),
                   foreground=TEXT_PRIMARY)
    
    style.configure('TOptionMenu',
                   padding=5,
                   font=('Segoe UI', 10),
                   foreground=TEXT_PRIMARY)
    
    # Additional modern styles
    style.configure('Card.TFrame',
                   background=BACKGROUND,
                   relief='solid',
                   borderwidth=1)
    
    style.configure('Header.TLabel',
                   font=('Segoe UI', 12, 'bold'),
                   foreground=TEXT_PRIMARY,
                   background=WHITE)
    
    style.configure('Field.TLabel',
                   font=('Segoe UI', 10),
                   background=WHITE,
                   foreground=TEXT_PRIMARY)
    
    style.configure('Modern.TEntry',
                   padding=5,
                   relief='solid',
                   borderwidth=1,
                   foreground=TEXT_PRIMARY)
    
    style.configure('Modern.TRadiobutton',
                   background=WHITE,
                   font=('Segoe UI', 10),
                   foreground=TEXT_PRIMARY)
    
    style.configure('Modern.TMenubutton',
                   padding=5,
                   relief='solid',
                   background=WHITE,
                   foreground=TEXT_PRIMARY)
    
    style.configure('Primary.TButton',
                   background=BLUE_PRIMARY,
                   foreground=WHITE,
                   padding=10,
                   font=('Segoe UI', 10, 'bold'))
    
    style.configure('Secondary.TButton',
                   background=BACKGROUND,
                   foreground=BLUE_PRIMARY,
                   padding=10,
                   font=('Segoe UI', 10))
    
    style.configure('TSeparator',
                   background=BORDER)

    # Window sizing and positioning
    screen_width = ctypes.windll.user32.GetSystemMetrics(0)
    screen_height = ctypes.windll.user32.GetSystemMetrics(1)
    usable_width = ctypes.windll.user32.GetSystemMetrics(78)
    usable_height = ctypes.windll.user32.GetSystemMetrics(79)
    
    window_width = min(1900, usable_width)
    window_height = min(1000, usable_height)
    
    # Position window at the top of the screen
    x_coordinate = (screen_width - window_width) // 2
    y_coordinate = 10  # 10 pixels from top of screen
    
    window.geometry(f"{window_width}x{window_height}+{x_coordinate}+{y_coordinate}")
    
    # Ensure window is active and visible
    window.lift()
    window.focus_force()
    
    window.resizable(True, False)
    
    # Configure main grid
    window.grid_rowconfigure(0, weight=1)
    window.grid_rowconfigure(1, weight=1)
    window.grid_columnconfigure(0, weight=0)
    window.grid_columnconfigure(1, weight=1)
    
    # Define input frame dimensions
    input_frame_width = 850  # Width for input frame
    input_frame_height = 750  # Height for input frame
    
    # Create modern frames
    input_frame = ttk.Frame(
        master=window,
        padding="10 10 10 10",
        style='Card.TFrame',
        width=input_frame_width,
        height=input_frame_height
    )
    input_frame.grid(row=0, column=0, sticky='nsew', padx=20, pady=10)
    input_frame.grid_propagate(True)
    
    # Configure columns and rows with more space
    input_frame.columnconfigure([0, 1, 2, 3], weight=1, minsize=850 / 4, uniform='column')
    input_frame.rowconfigure([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15], weight=1, minsize=35)  # Reduced minsize from 40

    # Define row indices as attributes of input_frame
    input_frame.h1_row = 0        # First separator
    input_frame.config_label_row = 1  # "CONFIGURATION" header
    input_frame.test_row = 2      # Select Test Type
    input_frame.h2_row = 3        # Second separator
    input_frame.params_label_row = 4  # "TEST PARAMETERS" header
    input_frame.axis_row = 5      # Axis Name
    input_frame.travel_row = 6    # Total Travel
    input_frame.step_row = 7      # Step Size
    input_frame.units_row = 8     # Units
    input_frame.h3_row = 9        # Third separator
    input_frame.doc_label_row = 10  # "DOCUMENTATION" header
    input_frame.job_row = 11      # Stage Serial Number
    input_frame.stage_row = 12    # Stage Part Number
    input_frame.op_row = 13       # Operator
    input_frame.comm_row = 14     # Comments
    input_frame.h4_row = 15       # Fourth separator
    input_frame.run_row = 16      # Run/Import buttons
    input_frame.out_row = 17      # Output area

    # Configure rows with proper spacing
    input_frame.rowconfigure(list(range(18)), weight=1, minsize=35)
    input_frame.rowconfigure(input_frame.out_row, minsize=4)

    # Create horizontal separators with modern styling
    for row in [input_frame.h1_row, input_frame.h2_row, input_frame.h3_row, input_frame.h4_row]:
        separator = tk.Frame(
            input_frame,
            height=1,
            bg=BORDER,  # Match the border color
            bd=0,
            highlightthickness=0
        )
        separator.grid(row=row, column=0, columnspan=4, sticky='ew', padx=10, pady=10)
        separator.grid_propagate(False)  # Maintain the height

    # Load stored data or set defaults
    axis_value = stored_data.get("axis_name", "X")
    travel_value = stored_data.get("travel", 360)
    step_value = stored_data.get("step_size", 15)
    st_serial_value = stored_data.get("stage_serial_number", '"Stage Serial Number"')
    op_value = stored_data.get("operator", '"Your Initials"')
    stage_value = stored_data.get("part_number", '"Part Number"')
    comm_value = stored_data.get("comments", "")

    # Configure plot frame with modern styling
    plot_frame = ttk.Frame(window, padding="10 10 10 10", style='Card.TFrame')
    plot_frame.grid(row=0, column=1, rowspan=2, sticky='nsew', padx=10, pady=10)
    plot_frame.grid_propagate(False)  # Maintain size for plot widget
    
    # Text output frame with modern styling
    text_frame = ttk.Frame(window, padding="10 10 10 10", style='Card.TFrame')
    text_frame.grid(row=1, column=0, sticky='nsew', padx=10, pady=10)
    
    # Configure text widget with modern styling
    txt_outStr = tk.Text(
        text_frame,
        wrap=tk.WORD,
        font=('Consolas', 10),
        fg=TEXT_PRIMARY,
        bg=WHITE,
        insertbackground=TEXT_PRIMARY,
        height=10,
        relief='solid',
        borderwidth=1,
        padx=10,
        pady=10
    )
    txt_outStr.grid(row=0, column=0, sticky='nsew')
    
    # Modern scrollbar
    scrollbar = ttk.Scrollbar(text_frame, orient='vertical', command=txt_outStr.yview)
    scrollbar.grid(row=0, column=1, sticky='ns')
    txt_outStr.configure(yscrollcommand=scrollbar.set)
    
    # Configure text frame grid
    text_frame.grid_rowconfigure(0, weight=1)
    text_frame.grid_columnconfigure(0, weight=1)
    
    # Initialize logger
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
        Function to handle live plotting. Sets up the plot, initializes the animation,
        and manages updates from a queue.
        """
        global ani, forward_line, reverse_line, canvas, fig, ax
    
        # Define modern plot styling
        plt.style.use('seaborn-v0_8-whitegrid')
        
        # Define font settings
        label_font = {'family': 'Segoe UI', 'weight': 'normal', 'size': 12}
        title_font = {'family': 'Segoe UI', 'weight': 'bold', 'size': 14}
        tick_font = {'family': 'Segoe UI', 'size': 10}
    
        # Create a new figure with modern styling
        fig = plt.figure(figsize=(10, 6), dpi=100, facecolor=BACKGROUND)
        ax = fig.add_subplot(111)
        
        # Configure plot aesthetics
        ax.set_facecolor(BACKGROUND)
        ax.grid(True, linestyle='--', alpha=0.7, color='#E1E1E1')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#E1E1E1')
        ax.spines['bottom'].set_color('#E1E1E1')
        
        # Set labels with modern styling
        ax.set_xlabel("Position", fontdict=label_font, color=BLUE_PRIMARY)
        ax.set_ylabel(f"{test_type}", fontdict=label_font, color=BLUE_PRIMARY)
        ax.set_title(f"{test_type} Measurement", fontdict=title_font, color=TEXT_PRIMARY)
    
        # Initialize the line objects with modern styling
        forward_line, = ax.plot([], [], 
                              color=BLUE_PRIMARY,
                              linewidth=2,
                              marker='o',
                              markersize=6,
                              label='Forward',
                              alpha=0.8)
    
        # Set font size for tick labels
        ax.tick_params(axis='both', which='major', labelsize=tick_font['size'])
        
        # Configure plot frame
        plot_frame = ttk.Frame(window, padding="10 10 10 10", style='Card.TFrame')
        plot_frame.grid(row=0, column=1, rowspan=2, sticky='nsew', padx=10, pady=10)
        
        # Create canvas with proper sizing
        canvas = FigureCanvasTkAgg(fig, master=plot_frame)
        canvas.get_tk_widget().grid(row=0, column=0, sticky='nsew')
        
        # Configure plot frame grid
        plot_frame.grid_rowconfigure(0, weight=1)
        plot_frame.grid_columnconfigure(0, weight=1)
        
        # Add legend with modern styling
        ax.legend(loc='upper right',
                 frameon=True,
                 fancybox=True,
                 shadow=True,
                 prop={'family': 'Segoe UI', 'size': 10})
        
        # Tight layout to prevent label cutoff
        plt.tight_layout()
    
        def update_plot(frame):
            """
            Update function for the animation.
            Processes any new data in the queue and updates the plot accordingly.
            """
            try:
                while not forward_queue.empty():
                    feedback, data = forward_queue.get_nowait()
                    if feedback and data:
                        forward_line.set_data(feedback, data)
                        ax.relim()
                        ax.autoscale_view()
                        canvas.draw_idle()  # Use draw_idle instead of draw for better performance
            except queue.Empty:
                pass  # Queue is empty, nothing to update
            except Exception as e:
                print(f"Error in plot update: {e}")
            return forward_line,  # Return the line artist for the animation
    
        # Initialize animation with modern interval and explicit save_count
        ani = FuncAnimation(fig, update_plot, interval=100, blit=True, cache_frame_data=False)
    
        def on_close(event):
            global is_plot_running, ani
            try:
                if ani is not None and hasattr(ani, 'event_source') and ani.event_source is not None:
                    ani.event_source.stop()
            except Exception:
                pass  # Ignore any errors during animation cleanup
            plt.close(fig)
            is_plot_running = False
            stop_server()
            cleanup_resources()
    
        fig.canvas.mpl_connect('close_event', on_close)
    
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
            global feedback, forward, rawforward
            
            # Initialize data lists if they don't exist
            if 'rawforward' not in globals():
                rawforward = []
            if 'feedback' not in globals():
                feedback = []
            if 'forward' not in globals():
                forward = []
            
            while True:
                try:
                    data = clientsocket.recv(1024)
                    if not data:
                        break
                    
                    data = data.decode('utf-8').split(',')
                    
                    # Process each item in the received data
                    for item in data:
                        if 'clear' in item:
                            # Reset all data lists
                            rawforward.clear()
                            feedback.clear()
                            forward.clear()
                            # Put empty data in queue to clear plot
                            forward_queue.put(([], []))
                            continue
                            
                        if "feedback" in item:
                            # Get the position value
                            pos = float(item.split(":")[1].strip())
                            feedback.append(pos)
                            
                        elif "data" in item:
                            # Get the measurement value
                            value = float(item.split(":")[1].strip())
                            rawforward.append(value)
                            
                            # Calculate detrended and centered data
                            if len(rawforward) >= 2:
                                # Calculate slope between first and current point
                                x1, x2 = feedback[0], feedback[-1]
                                y1, y2 = rawforward[0], rawforward[-1]
                                slope = (y2 - y1) / (x2 - x1) if x2 != x1 else 0
                                intercept = y1 - slope * x1
                                
                                # Calculate trend for all points
                                trend = [slope * x + intercept for x in feedback]
                                
                                # Remove trend and center
                                detrended = [y - t for y, t in zip(rawforward, trend)]
                                mean_value = sum(detrended) / len(detrended)
                                forward = [d - mean_value for d in detrended]
                            else:
                                forward = [0]
                            
                            # Put the complete datasets in the queue for plotting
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
        Runs the rotary calibration test. Handles user input, setup, execution, and resource cleanup.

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
    
    # Base styles that can be extended
    base_style = {
        "bg": BACKGROUND,
        "relief": "flat",
        "padx": 12,
        "pady": 6
    }
    
    # Main input field labels (bolder, darker)
    main_label_style = {
        **base_style,
        "fg": TEXT_PRIMARY,
        "font": ("Segoe UI Semibold", 11),
        "anchor": "w"  # Left-align text
    }
    
    # Supporting field labels (regular weight, slightly lighter)
    supporting_label_style = {
        **base_style,
        "fg": "#252423",  # Match the dark gray
        "font": ("Segoe UI", 10),
        "anchor": "w"  # Left-align text
    }
    
    # Entry field configurations
    entry_style = {
        "relief": "solid",
        "borderwidth": 1,
        "highlightthickness": 1,
        "highlightbackground": BORDER,
        "highlightcolor": BORDER,
        "bg": BACKGROUND,
        "fg": TEXT_PRIMARY,
        "insertbackground": TEXT_PRIMARY
    }

    # Radio button style
    radio_style = {
        "bg": BACKGROUND,
        "fg": TEXT_SECONDARY,
        "selectcolor": WHITE,
        "activebackground": BACKGROUND,
        "activeforeground": BLUE_PRIMARY,
        "font": ("Segoe UI Semibold", 10),
        "cursor": "hand2"
    }

    # Section headers with modern styling
    section_font = font.Font(family="Segoe UI", size=9, weight="bold")
    section_style = {
        "bg": BACKGROUND,
        "fg": TEXT_SECONDARY,
        "font": section_font,
        "pady": 5
    }

    # Add section headers
    lbl_config = tk.Label(master=input_frame, text="CONFIGURATION", **section_style)
    lbl_config.grid(row=input_frame.config_label_row, column=0, columnspan=3, sticky='w', padx=10)

    lbl_params = tk.Label(master=input_frame, text="TEST PARAMETERS", **section_style)
    lbl_params.grid(row=input_frame.params_label_row, column=0, columnspan=3, sticky='w', padx=10)

    lbl_doc = tk.Label(master=input_frame, text="DOCUMENTATION", **section_style)
    lbl_doc.grid(row=input_frame.doc_label_row, column=0, columnspan=3, sticky='w', padx=10)

    # Test Type Selection with modern styling
    lbl_test = tk.Label(input_frame, text="Select Test Type:", **main_label_style)
    lbl_test.grid(row=input_frame.test_row, column=0, padx=5, pady=5)
    
    direction = tk.StringVar(value=0)
    flat = tk.Radiobutton(
        input_frame,
        text="Flatness",
        variable=direction,
        value="flat",
        command=test_type_def,
        **radio_style
    )
    flat.grid(row=input_frame.test_row, column=1, padx=5, pady=5)
    
    straight = tk.Radiobutton(
        input_frame,
        text="Straightness",
        variable=direction,
        value="straight",
        command=test_type_def,
        **radio_style
    )
    straight.grid(row=input_frame.test_row, column=2, padx=5, pady=5)
    
    # Input fields with modern styling
    lbl_axis = tk.Label(input_frame, text="Axis Name", **main_label_style)
    lbl_axis.grid(row=input_frame.axis_row, column=0, padx=5, pady=5, sticky='w')
    
    var_axis = tk.StringVar(value=axis_value)
    ent_axis = ttk.Entry(input_frame, textvariable=var_axis, style='Modern.TEntry')
    ent_axis.grid(row=input_frame.axis_row, column=1, padx=5, pady=5, sticky='ew')
    
    # Total Travel Input with modern styling
    lbl_travel = tk.Label(input_frame, text="Total Travel", **main_label_style)
    lbl_travel.grid(row=input_frame.travel_row, column=0, padx=5, pady=5, sticky='w')
    
    var_travel = tk.DoubleVar(value=travel_value)
    ent_travel = ttk.Entry(input_frame, textvariable=var_travel, style='Modern.TEntry')
    ent_travel.grid(row=input_frame.travel_row, column=1, padx=5, pady=5, sticky='ew')
    
    # Step Size Input with modern styling
    lbl_step_size = tk.Label(input_frame, text="Step Size", **main_label_style)
    lbl_step_size.grid(row=input_frame.step_row, column=0, padx=5, pady=5, sticky='w')
    
    var_step = tk.DoubleVar(value=step_value)
    ent_step_size = ttk.Entry(input_frame, textvariable=var_step, style='Modern.TEntry')
    ent_step_size.grid(row=input_frame.step_row, column=1, padx=5, pady=5, sticky='ew')
    
    # Units Selection with modern styling
    lbl_units = tk.Label(input_frame, text="Indicator Units:", **main_label_style)
    lbl_units.grid(row=input_frame.units_row, column=0, padx=5, pady=5, sticky='w')
    
    unit_var = tk.StringVar(value='\u03bCm')
    unit_var.trace_add('write', unit_def)
    unit_menu = ttk.OptionMenu(
        input_frame,
        unit_var,
        unit_var.get(),
        *["\u03BCm", "in"],
        style='Modern.TMenubutton'
    )
    unit_menu.grid(row=input_frame.units_row, column=1, padx=5, pady=5, sticky='ew')
    
    # Documentation fields with modern styling
    lbl_st_serial = tk.Label(input_frame, text="Stage Serial Number", **main_label_style)
    lbl_st_serial.grid(row=input_frame.job_row, column=0, padx=5, pady=5, sticky='w')
    
    var_st_serial = tk.StringVar(value=st_serial_value)
    ent_st_serial = ttk.Entry(input_frame, textvariable=var_st_serial, style='Modern.TEntry')
    ent_st_serial.grid(row=input_frame.job_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
    lbl_op = tk.Label(input_frame, text="Operator", **main_label_style)
    lbl_op.grid(row=input_frame.op_row, column=0, padx=5, pady=5, sticky='w')
    
    var_op = tk.StringVar(value=op_value)
    ent_op = ttk.Entry(input_frame, textvariable=var_op, style='Modern.TEntry')
    ent_op.grid(row=input_frame.op_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
    lbl_stage = tk.Label(input_frame, text="Stage Part Number", **main_label_style)
    lbl_stage.grid(row=input_frame.stage_row, column=0, padx=5, pady=5, sticky='w')
    
    var_stage = tk.StringVar(value=stage_value)
    ent_stage = ttk.Entry(input_frame, textvariable=var_stage, style='Modern.TEntry')
    ent_stage.grid(row=input_frame.stage_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
    lbl_comments = tk.Label(input_frame, text="Comments", **main_label_style)
    lbl_comments.grid(row=input_frame.comm_row, column=0, padx=5, pady=5, sticky='w')
    
    var_comm = tk.StringVar(value=comm_value)
    ent_comments = ttk.Entry(input_frame, textvariable=var_comm, style='Modern.TEntry')
    ent_comments.grid(row=input_frame.comm_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
    # Action buttons with modern styling
    btn_import = ttk.Button(
        input_frame,
        text="Import Data",
        command=import_data,
        style='Secondary.TButton'
    )
    btn_import.grid(row=input_frame.run_row, column=0, padx=5, pady=5, sticky='ew')
    
    btn_run = ttk.Button(
        input_frame,
        text="Run Test",
        command=start_test,
        style='Primary.TButton'
    )
    btn_run.grid(row=input_frame.run_row, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
    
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