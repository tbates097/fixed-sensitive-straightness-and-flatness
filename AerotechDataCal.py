# -*- coding: utf-8 -*-
"""
Created on Fri Apr 26 09:12:26 2024

@author: tbates
"""
import tkinter as tk
from tkinter import messagebox, font
import automation1 as a1
import math
import os
from collections import deque
import sys
from datetime import datetime

sys.path.append(r"K:\10. Released Software\Systems Manufacturing Support\Shared")
#sys.path.append(r"C:\Users\tbates\Python\shared")
from Logger import TextLogger

class data_and_cal:
    """
    This script will import values from A1 to use to populate Aerotech Standard Cal and data files.
    """

    def __init__(self, test_type, st_serial, current_date, current_time, axis, stage_type, step_size, for_pos_fbk, units, oper, rounding, preload, **kwargs):
        self.test_type = test_type
        self.st_serial = st_serial
        self.current_date = current_date
        self.current_time = current_time
        self.axis = axis
        self.stage_type = stage_type
        self.step_size = step_size
        self.for_pos_fbk = for_pos_fbk
        self.units = units
        self.oper = oper
        self.rounding = rounding
        self.preload = preload
    
        self.set_kwargs(kwargs)

        self.root = tk.Tk()
        self.root.withdraw()

    def set_kwargs(self, kwargs):
        self.rev_pos_fbk = kwargs.get('rev_pos_fbk', [])
        self.forward_X = kwargs.get('forward_X', [])
        self.forward_Y = kwargs.get('forward_Y', [])
        self.reverse_X = kwargs.get('reverse_X', [])
        self.reverse_Y = kwargs.get('reverse_Y', [])
        self.forward_data = kwargs.get('forward_data', [])
        self.reverse_data = kwargs.get('reverse_data', [])
        self.col_axis_X = kwargs.get('col_axis_X', '')
        self.col_axis_Y = kwargs.get('col_axis_Y', '')
        self.col_axis = kwargs.get('col_axis', '')
        self.speed = kwargs.get('speed', 0)
        self.is_cal = kwargs.get('is_cal', False)
        self.data = kwargs.get('data', 0)
        self.file_path = kwargs.get('file_path', '')
        self.dia = kwargs.get('dia','')
        self.drive = kwargs.get('drive', '')
        self.temp = kwargs.get('temp', '')
        self.test_name = kwargs.get('test_name', '')
        self.sys_serial =kwargs.get('sys_serial', '')
        self.start_pos = kwargs.get('start_pos', '')  
    
    def basic_data_file(self):
        self.set_file_paths(str(self.test_type), f'_{self.test_type}.dat')

        with open(self.data_file_name, 'w') as f:
            self.write_file_header(f)
            combined_fbk, combined_data = self.combine_data_lists()

            self.write_data_to_file(f, combined_fbk, combined_data)

    def set_file_paths(self, folder, file_suffix):
        self.start_path = 'O:/'  # Base path
        search_str = 'MA Flatness Test'  # Use the first 6 characters of the serial number
        self.folder_path = self.find_folder(self.start_path, search_str)
        
        # Extract the parent folder (MA Flatness Test directory)
        parent_folder = os.path.dirname(self.folder_path)
        
        # Create a new stage folder using stage_type under the parent folder
        stage_folder = os.path.join(parent_folder, self.stage_type)
        os.makedirs(stage_folder, exist_ok=True)
        
        # Create a timestamped folder - now using stage_folder instead of self.folder_path
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.data_file_path = os.path.join(stage_folder, 'TestData', f'{self.st_serial}-{self.axis}', folder, timestamp)
        os.makedirs(self.data_file_path, exist_ok=True)
        
        self.data_file_name = os.path.join(self.data_file_path, f'{self.st_serial}-{self.axis}{file_suffix}')
    
    def write_file_header(self, f):
        f.write(
            'JobName : N/A\n'
            f'DateTime : {self.current_date} {self.current_time}\n'
            f'OperatorName : {self.oper}\n'
            'LaserID : \n'
            f'StageLabel : {self.stage_type}\n'
            'Calibrated : 0\n'
            f'Preload : {self.preload}\n'
            'ControllerVerison : Automation1\n'
            'Iterations : 1\n'
            'BiDirectional : 0\n'
            'EncoderDirection : 1\n'
            'ConversionFactor : 1\n'
            'BacklashDistance : 0\n'
            'CountsPerUnit : N/A\n'
            'TestType : Accuracy\n'
            'OpticLocation : DEFAULT\n'
            'Payload : OPTICS\n'
            'CalibrationFile : None\n'
            'HomePositionSet : 0\n'
            'TestOrientation : Horizontal\n'
            'MotionDirection : 1\n'
            'AmplifierType : CP Rev(B) @ 10 Amps\n'
            'MoveVelocity : N/A\n'
            'MoveAcceleration : 3.33\n'
            'DriveFeedbackType : N/A\n'
            'DriveEncoderMultiplier : 570\n'
            'FirmwareVersion : 5.6.1.8\n'
            f'StageSerialNumber : {self.st_serial}\n'
            '\n'
            'Calibration File Settings\n'
            'AxisIndex : N/A\n'
            f'StepSize : {self.step_size}\n'
            'HomeDirection : N/A\n'
            'HomeOffset : N/A\n'
            'LimitToLimitDistance : 0\n'
            'RolloverCounts : N/A\n'
            'MotionDirection : 1\n'
            'EncoderFamily : I\n'
            '\n'
            'Ignored\n'
            '\n'
            f'Position     {self.axis} Data     Temperature\n'
            ':START\n'
        )
    
    def combine_data_lists(self):
        combined_data = self.forward_data
        combined_fbk = self.for_pos_fbk

        # Position data (always in mm) - round to 1 decimal if step size is fractional, otherwise 0
        pos_round = 1 if self.step_size % 1 != 0 else 0
        combined_fbk = list(map(str, map(lambda x: round(float(x), pos_round), combined_fbk)))
        
        # Measurement data - use self.rounding which contains the correct value (3 or 6)
        combined_data = list(map(str, map(lambda x: round(float(x), self.rounding), combined_data)))

        return combined_fbk, combined_data
    
    def write_data_to_file(self, f, combined_fbk, combined_data):
        for fbk, data in zip(combined_fbk, combined_data):
            f.write(f'{fbk}     {data}     23\n')

    def find_folder(self, base_path, search_str):
        try:
            # Use a queue for breadth-first search
            queue = deque([base_path])
            
            while queue:
                current_path = queue.popleft()
                
                try:
                    with os.scandir(current_path) as it:
                        for entry in it:
                            if entry.is_dir():  # Check if the entry is a directory
                                # Check if the search string is in the directory name
                                if search_str in entry.name:
                                    # Create new folder with serial number
                                    serial_folder = os.path.join(entry.path, self.st_serial)
                                    if not os.path.exists(serial_folder):
                                        os.makedirs(serial_folder)
                                    return serial_folder  # Return the new folder path instead
                                
                                # Add subdirectory to the queue for later checking
                                queue.append(entry.path)
                
                except PermissionError as e:
                    print(f"PermissionError accessing {current_path}: {e}")
                    continue
                except FileNotFoundError as e:
                    print(f"FileNotFoundError: {e}")
                    continue
                except Exception as e:
                    print(f"An unexpected error occurred at {current_path}: {e}")
                    continue

        except Exception as e:
            print(f"An error occurred in the main function: {e}")

        return None  # Return None if the folder isn't found
