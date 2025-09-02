#!/usr/bin/env python3
"""
Time Patterns Database for ML Training
Contains comprehensive time patterns from all timesheet formats
"""

# Time patterns data - positive examples (label = 1)
TIME_PATTERNS = [
    # ===== VISION API LABELED FORMATS =====
    # Time In patterns
    "Time In: 7:00 AM",
    "Time In: 8:00 AM",
    "Time In: 6:30 AM",
    "Time In: 9:15 AM",
    "Time In: 7:45 AM",
    "Time In: 6:00 AM",  # Early shift
    "Time In: 10:00 AM", # Late start
    "Time In: 11:30 PM", # Night shift
    "Time In: 12:00 AM", # Midnight
    "Time In: 5:30 AM",  # Very early
    
    # Time Out patterns
    "Time Out: 3:30 PM",
    "Time Out: 4:00 PM", 
    "Time Out: 5:15 PM",
    "Time Out: 6:45 PM",
    "Time Out: 11:30 PM",
    "Time Out: 2:00 PM",  # Early end
    "Time Out: 8:00 PM",  # Late end
    "Time Out: 12:00 AM", # Midnight end
    "Time Out: 7:30 AM",  # Morning end (night shift)
    "Time Out: 1:45 PM",  # Afternoon end
    
    # Meal break patterns
    "Meal Start: 12:00 PM",
    "Meal Start: 11:30 AM",
    "Meal Start: 1:00 PM",
    "Meal Start: 12:30 PM",
    "Meal Start: 11:00 AM",  # Early lunch
    "Meal Start: 2:00 PM",   # Late lunch
    "Meal Start: 6:00 PM",   # Dinner break
    
    "Meal End: 12:30 PM",
    "Meal End: 12:00 PM",
    "Meal End: 1:30 PM", 
    "Meal End: 1:00 PM",
    "Meal End: 11:30 AM",    # Early lunch end
    "Meal End: 2:30 PM",     # Late lunch end
    "Meal End: 6:30 PM",     # Dinner break end
    
    # Break patterns
    "Break Start: 10:00 AM",
    "Break Start: 3:00 PM",
    "Break Start: 9:30 AM",
    "Break Start: 2:15 PM",
    "Break End: 10:15 AM",
    "Break End: 3:15 PM",
    "Break End: 9:45 AM", 
    "Break End: 2:30 PM",
    
    # ===== VISION API COLUMN FORMATS (OCR with newlines) =====
    # Multi-row time columns (from actual OCR logs)
    "Time In\n7:30 AM\n7:30 AM\n7:30 AM\n7:30 AM\n7:00 AM",
    "Time Out\n4:00 PM\n4:00 PM\n4:00 PM\n4:00 PM\n3:30 PM",
    "Meal Break\n12:00 PM\n12:00 PM\n12:00 PM\n12:00 PM\n12:00 PM",
    "Time In\n6:00 AM\n6:30 AM\n7:00 AM\n6:45 AM\n7:15 AM",
    "Time Out\n2:30 PM\n3:00 PM\n3:30 PM\n4:00 PM\n4:30 PM",
    "Break\n10:00 AM\n10:15 AM\n10:30 AM\n10:00 AM\n10:45 AM",
    
    # Single column headers
    "Time In\n7:30 AM",
    "Time Out\n4:00 PM",
    "Meal\n12:00 PM",
    "Break\n10:15 AM",
    
    # ===== ALEXIS BROOMES TIME RANGE FORMAT (HH:MM - HH:MM) =====
    # Standard 8-hour shifts
    "08:00 - 17:13",
    "08:00 - 17:47", 
    "08:00 - 18:00",
    "07:30 - 16:30",
    "09:00 - 17:30",
    "07:00 - 15:30",
    "06:30 - 15:00",
    "09:30 - 18:00",
    
    # 12-hour shifts
    "07:00 - 19:00",
    "19:00 - 07:00",  # Night shift
    "06:00 - 18:00",
    "18:00 - 06:00",  # Night shift
    
    # Part-time shifts
    "09:00 - 13:00",  # 4 hours
    "14:00 - 18:00",  # 4 hours
    "10:00 - 14:00",  # 4 hours
    "15:00 - 19:00",  # 4 hours
    
    # Unusual shifts
    "23:00 - 07:00",  # Overnight
    "22:30 - 06:30",  # Overnight
    "05:00 - 13:00",  # Early morning
    "13:00 - 21:00",  # Afternoon/evening
    
    # ===== AMN FLEX/SHIFTWISE TIME FORMAT (4-digit military) =====
    # Standard day shifts
    "0800-1630",  # 8:00 AM - 4:30 PM
    "0730-1500",  # 7:30 AM - 3:00 PM
    "0900-1730",  # 9:00 AM - 5:30 PM
    "0700-1530",  # 7:00 AM - 3:30 PM
    "0630-1500",  # 6:30 AM - 3:00 PM
    "1000-1830",  # 10:00 AM - 6:30 PM
    
    # Evening/night shifts  
    "1500-2330",  # 3:00 PM - 11:30 PM
    "2300-0700",  # 11:00 PM - 7:00 AM (overnight)
    "1200-2000",  # 12:00 PM - 8:00 PM
    "0600-1430",  # 6:00 AM - 2:30 PM
    "1600-0000",  # 4:00 PM - 12:00 AM
    "0000-0800",  # 12:00 AM - 8:00 AM
    
    # Complex shifts
    "1059-2325",  # From actual logs
    "0545-1415",  # Early start
    "1330-2200",  # Afternoon start
    "2200-0630",  # Full overnight
    
    # ===== MOBILE TIME CARD FORMAT (Day + times) =====
    # Monday through Friday patterns
    "Mon 07:52 16:29",
    "Tue 06:58 15:49", 
    "Wed 06:58 15:29",
    "Thu 08:48 15:59",
    "Fri 06:55 15:25",
    "Sat 09:00 17:00",
    "Sun 10:00 18:00",
    
    # Full day names
    "Monday 07:30 16:00",
    "Tuesday 08:00 16:30",
    "Wednesday 07:45 16:15", 
    "Thursday 08:15 16:45",
    "Friday 07:00 15:30",
    "Saturday 09:00 17:00",
    "Sunday 10:00 18:00",
    
    # With shift indicators
    "Mon AM 07:00 15:00",
    "Tue PM 15:00 23:00",
    "Wed Night 23:00 07:00",
    "Thu Day 08:00 16:00",
    "Fri Eve 16:00 00:00",
    
    # ===== MEDEFIS FORMAT (12-hour AM/PM) =====
    # Morning times
    "06:00 AM",
    "06:30 AM", 
    "07:00 AM",
    "07:30 AM",
    "08:00 AM",
    "08:30 AM",
    "09:00 AM",
    "09:30 AM",
    "10:00 AM",
    "10:30 AM",
    "11:00 AM",
    "11:30 AM",
    
    # Noon and afternoon
    "12:00 PM",  # Noon
    "12:30 PM",
    "01:00 PM",
    "01:30 PM",
    "02:00 PM",
    "02:30 PM",
    "03:00 PM",
    "03:30 PM",
    "04:00 PM",
    "04:30 PM",
    "05:00 PM",
    "05:30 PM",
    
    # Evening times
    "06:00 PM",
    "06:30 PM",
    "07:00 PM",
    "07:23 PM",  # From actual logs
    "07:32 PM",  # From actual logs
    "08:00 PM",
    "08:30 PM",
    "09:00 PM",
    "09:30 PM",
    "10:00 PM",
    "10:30 PM",
    "11:00 PM",
    "11:30 PM",
    
    # Midnight and early morning
    "12:00 AM",  # Midnight
    "12:30 AM",
    "01:00 AM",
    "01:30 AM",
    "02:00 AM",
    "02:30 AM",
    "03:00 AM",
    "03:30 AM",
    "04:00 AM", 
    "04:30 AM",
    "05:00 AM",
    "05:30 AM",
    
    # Precise times from logs
    "06:57 AM",  # From actual logs
    "07:23 PM",  # From actual logs
    "10:15 AM",
    "02:45 PM",
    "11:17 PM",
    "04:33 AM",
    
    # ===== 24-HOUR FORMAT (Military time) =====
    # Early morning (00:00 - 06:00)
    "00:00",  # Midnight
    "00:15",  # 12:15 AM
    "00:30",  # 12:30 AM
    "00:45",  # 12:45 AM
    "01:00",  # 1:00 AM
    "01:30",  # 1:30 AM
    "02:00",  # 2:00 AM
    "02:30",  # 2:30 AM
    "03:00",  # 3:00 AM
    "03:30",  # 3:30 AM
    "04:00",  # 4:00 AM
    "04:30",  # 4:30 AM
    "05:00",  # 5:00 AM
    "05:30",  # 5:30 AM
    
    # Morning (06:00 - 12:00)
    "06:00",
    "06:30", 
    "07:00",
    "07:30",
    "08:00",
    "08:30",
    "09:00",
    "09:30",
    "10:00",
    "10:30",
    "11:00",
    "11:30",
    
    # Afternoon (12:00 - 18:00)
    "12:00",  # Noon
    "12:30",
    "13:00",  # 1:00 PM
    "13:30",  # 1:30 PM
    "14:00",  # 2:00 PM
    "14:30",  # 2:30 PM
    "15:00",  # 3:00 PM
    "15:30",  # 3:30 PM
    "16:00",  # 4:00 PM
    "16:30",  # 4:30 PM
    "17:00",  # 5:00 PM
    "17:30",  # 5:30 PM
    
    # Evening (18:00 - 24:00)
    "18:00",  # 6:00 PM
    "18:30",  # 6:30 PM
    "19:00",  # 7:00 PM
    "19:30",  # 7:30 PM
    "20:00",  # 8:00 PM
    "20:30",  # 8:30 PM
    "21:00",  # 9:00 PM
    "21:30",  # 9:30 PM
    "22:00",  # 10:00 PM
    "22:30",  # 10:30 PM
    "23:00",  # 11:00 PM
    "23:30",  # 11:30 PM
    "23:45",  # 11:45 PM
    "23:59",  # 11:59 PM
    
    # ===== TIME RANGES WITH VARIOUS SEPARATORS =====
    # Hyphen separator
    "08:00-16:00",
    "07:30-15:30",
    "09:00-17:00",
    "16:00-00:00",  # Evening to midnight
    "00:00-08:00",  # Midnight to morning
    
    # Space-dash-space separator  
    "08:00 - 16:00",
    "07:30 - 15:30",
    "09:00 - 17:00",
    
    # "to" separator
    "08:00 to 16:00",
    "07:30 to 15:30", 
    "09:00 to 17:00",
    
    # ===== TIMESTAMPED TIME ENTRIES =====
    # With seconds
    "08:00:00",
    "16:30:00",
    "12:00:00",
    "23:59:59",
    "00:00:01",
    
    # With milliseconds
    "08:00:00.000",
    "16:30:15.500",
    "12:00:30.750",
    
    # ISO 8601 time format
    "08:00:00Z",        # UTC
    "16:30:00-05:00",   # Eastern Time
    "12:00:00+00:00",   # UTC explicit
    "09:30:00-08:00",   # Pacific Time
    "14:45:00+01:00",   # Central European Time
    
    # ===== SHIFT IDENTIFIERS WITH TIMES =====
    # Named shifts
    "Day Shift: 08:00-16:00",
    "Evening Shift: 16:00-00:00",
    "Night Shift: 00:00-08:00",
    "Morning Shift: 06:00-14:00",
    "Afternoon Shift: 14:00-22:00",
    "Graveyard Shift: 22:00-06:00",
    
    # Abbreviated shifts
    "Day: 08:00-16:00",
    "Eve: 16:00-00:00", 
    "Night: 00:00-08:00",
    "AM: 06:00-14:00",
    "PM: 14:00-22:00",
    
    # ===== CLOCK-IN/CLOCK-OUT PATTERNS =====
    "Clock In: 07:30 AM",
    "Clock Out: 04:00 PM",
    "Clocked In: 08:00 AM",
    "Clocked Out: 05:00 PM",
    "Punch In: 07:45 AM",
    "Punch Out: 04:15 PM",
    "Start Time: 08:00 AM",
    "End Time: 04:30 PM",
    "Arrival: 07:30 AM",
    "Departure: 04:00 PM",
    
    # ===== BREAK AND MEAL TIME PATTERNS =====
    # Break times
    "Break: 10:00-10:15",
    "Break: 15:00-15:15", 
    "Morning Break: 09:30-09:45",
    "Afternoon Break: 14:30-14:45",
    "Coffee Break: 10:00 AM",
    "Rest Period: 15:00 PM",
    
    # Meal periods
    "Lunch: 12:00-13:00",
    "Lunch: 11:30-12:30",
    "Dinner: 18:00-19:00",
    "Meal Period: 12:00 PM",
    "Lunch Break: 12:30 PM",
    "Dinner Break: 06:00 PM",
    
    # ===== OVERTIME AND SPECIAL TIME INDICATORS =====
    "Overtime Start: 16:00",
    "Overtime End: 20:00", 
    "Double Time: 18:00-22:00",
    "Holiday Hours: 08:00-16:00",
    "Weekend Hours: 09:00-17:00",
    "Call-in Time: 02:30 AM",
    "Emergency Call: 11:45 PM",
    "Standby: 22:00-06:00",
    "On-call: 18:00-08:00",
    
    # ===== HEALTHCARE/MEDICAL TIMESHEET PATTERNS =====
    # Ohio State University Wexner Medical Center style patterns
    "08:00 - 17:13",  # Exact pattern from your data
    "08:00 - 17:47",  # Exact pattern from your data
    "08:00 - 18:00",  # Exact pattern from your data
    "08:00 - 16:30",
    "07:30 - 16:00",
    "09:00 - 17:30",
    "10:00 - 18:30",
    "11:00 - 19:00",
    "06:30 - 15:00",
    "07:00 - 15:30",
    
    # With dates and hours context (like your WORKED patterns)
    "May 11 WORKED 49.00 hrs",
    "May 12 WORKED 8.0 hrs", 
    "May 13 WORKED 9.75 hrs",
    "May 14 WORKED 10.00 hrs",
    "May 15 WORKED 9.25 hrs",
    "Jun 15 WORKED 8.5 hrs",
    "Jul 20 WORKED 7.75 hrs",
    "Aug 10 WORKED 12.0 hrs",
    
    # Hours patterns with specific values from your data
    "9.75 hrs",
    "10.00 hrs", 
    "9.25 hrs",
    "49.00 hrs",
    "8.0 hours per day",
    "40.0 hours total",
    "0.00 hrs",
    "11.95 hrs",
    "12.5 hrs",
    "7.25 hrs",
    
    # Multiple time ranges in sequence
    "08:00 - 17:13 Regular",
    "08:00 - 17:47 08:00 - 18:00",
    "08:00 - 18:00 08:00 - 18:00",
    "Regular 08:00 - 17:13",
    "ASSISTANT Regular 08:00 - 17:13",
    
    # Complex medical scheduling patterns
    "CC99802 | EXECUTIVE ASSISTANT Regular 08:00 - 17:13",
    "Regular Lunch 0.00 hrs Regular",
    "Charge 0.00 hrs 08:00 - 17:47",
    "Call Back Orientation On-Call 0.00 hrs",
    "Missed Meal 0.00 hrs",
    "Guaranteed 0.00 hr",
    
    # Department/unit specific patterns
    "Center 8.0 hours",
    "EXECUTIVE ASSISTANT 9.75 hrs",
    "Non-Clinical 10.00 hrs",
    "Ohio State University Wexner Medical Center",
    
    # Weekly schedule patterns
    "Monday through Friday: 8.0 hours per day",
    "Weekend: Not scheduled",
    "Week: May 11 - May 17, 2025",
    "Week ending: May 17, 2025",
    "Timesheet for the week ending: May 17, 2025",
    
    # Approval and signature time patterns
    "Approved Sunday Monday Tuesday Wednesday Thursday Friday",
    "Time In/Time Out",
    "Time Worked",
    "Total Hours: 40.0",
    "Overtime: 0.0",
    "Sick Leave: 0.0", 
    "Vacation: 0.0",
    
    # Day-specific time patterns
    "Sunday May 11",
    "Monday May 12", 
    "Tuesday May 13",
    "Wednesday May 14",
    "Thursday May 15",
    "Friday May 16",
    "Saturday May 17",
    
    # Time ranges with day context
    "Monday: 08:00 - 16:30",
    "Tuesday: 07:30 - 16:00", 
    "Wednesday: 08:00 - 17:00",
    "Thursday: 08:15 - 16:45",
    "Friday: 07:45 - 16:15",
    "Saturday: 09:00 - 17:00",
    "Sunday: 10:00 - 18:00",
    
    # Medical facility specific times
    "Shift Start: 07:00",
    "Shift End: 19:00",
    "Report Time: 06:45",
    "Clock Out: 19:15",
    "Bedside Time: 08:00-17:00",
    "Patient Care: 07:30-16:30",
    "Clinical Hours: 08:00-20:00",
    "Non-Clinical: 09:00-17:00",
    
    # Break and meal patterns for healthcare
    "Break 1: 10:00-10:15",
    "Lunch: 12:00-13:00", 
    "Break 2: 15:00-15:15",
    "Meal Period: 12:30-13:30",
    "Rest Break: 14:30-14:45",
    
    # On-call and emergency patterns  
    "On-Call Start: 17:00",
    "On-Call End: 07:00",
    "Call-In: 02:15 AM",
    "Emergency Response: 23:45",
    "Mandatory Overtime: 16:00-20:00",
    
    # Float pool and PRN patterns
    "Float: 07:00-19:00",
    "PRN: 15:00-23:00", 
    "Per Diem: 08:00-16:00",
    "Relief: 11:00-23:00",
    "Cover: 19:00-07:00",
    
    # Training and orientation time
    "Orientation: 08:00-17:00",
    "Training: 09:00-16:00",
    "Competency: 10:00-12:00",
    "Education: 13:00-15:00",
    "Skills Day: 08:00-16:00",
]

# Negative examples for time classifier
TIME_NEGATIVE_EXAMPLES = [
    # Worker names
    "Worker",
    "John Smith", 
    "Mary Johnson",
    "Employee Name",
    "Staff Member",
    
    # Date entries (not times)
    "Period",
    "2025-07-14",
    "07/15/2025",
    "May 15, 2024", 
    "Week Ending",
    "Pay Period",
    "timesheet for",
    
    # Healthcare-specific non-time text
    "ADIDAS Group Services Limited",
    "Ohio State University Wexner Medical Center",
    "Employee Number: 12345",
    "Department: Center", 
    "Robert Reeves",
    "Alexis Broomes",
    "To Timecar",
    "EXECUTIVE ASSISTANT",
    "CC99802",
    "Non-Clinical",
    "Approved",
    "Signature:",
    "Date:",
    "Employee:",
    
    # Job codes and descriptions (not times)
    "Job Code",
    "Position",
    "Title",
    "Department",
    "Unit",
    "Facility",
    "Location",
    "Manager",
    "Supervisor",
    
    # Administrative text
    "Instructions",
    "Submit by",
    "Approval required",
    "Review",
    "Print",
    "Save", 
    "Email",
    "Fax",
    "Phone",
    "Address",
    
    # Numbers that aren't times
    "Employee ID",
    "Badge Number",
    "Account Number",
    "Cost Center",
    "12345",
    "67890",
    "Page 1 of 2",
    "Version 1.0",
    "Form 123",
    
    # Text that might be confused with time
    "Regular Rate",
    "Overtime Rate", 
    "Total Pay",
    "Gross Pay",
    "Net Pay",
    "Deductions",
    "Benefits",
    "PTO Balance",
    "Sick Balance",
    
    # Hours entries (not times)
    "Hours:",
    "8.00 hours",
    "12.00 hours", 
    "40.00 hours",
    "Total Hours",
    "Regular Hours",
    "Overtime Hours",
    "Time Worked",
    "Hours Worked",
    
    # Day names only
    "Monday",
    "Tuesday",
    "Wednesday", 
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
    "Mon",
    "Tue", 
    "Wed",
    "Thu",
    "Fri",
    "Sat",
    "Sun",
    
    # Pay codes and categories
    "Regular Time",
    "Overtime",
    "Holiday Pay", 
    "Vacation",
    "Sick Leave",
    "Personal Time",
    "Comp Time",
    "PTO",
    "Holiday",
    
    # Project and client info  
    "Project Code",
    "Department",
    "Cost Center",
    "Client Name",
    "Location",
    "Job Site",
    
    # General text
    "Description",
    "Notes",
    "Comments",
    "Total",
    "Subtotal", 
    "Summary",
    "Report",
    "Timesheet",
    "Employee",
    "Supervisor",
    "Approved",
    "Submitted",
    
    # Numbers that could be confused
    "8.00",      # Hours, not time
    "12.00",     # Hours, not time  
    "40.00",     # Hours, not time
    "2025",      # Year, not time
    "100%",      # Percentage
    "12345",     # Random numbers
    
    # Hourly rates (not times)
    "$15.00",
    "$25.50",
    "$30.00/hr",
    "Rate: $20.00",
    "Hourly: $18.50",
]

def get_time_training_data():
    """Returns training data for time classifier"""
    training_data = []
    
    # Add positive examples (times)
    for time_pattern in TIME_PATTERNS:
        training_data.append((time_pattern, 1))
    
    # Add negative examples (non-times)
    for negative_example in TIME_NEGATIVE_EXAMPLES:
        training_data.append((negative_example, 0))
    
    return training_data

def get_time_patterns_count():
    """Returns the number of time patterns in the database"""
    return len(TIME_PATTERNS)

def get_sample_time_patterns(count=10):
    """Returns a sample of time patterns for testing"""
    return TIME_PATTERNS[:count]

if __name__ == "__main__":
    # Test the data loading
    training_data = get_time_training_data()
    positive_examples = [x for x, y in training_data if y == 1]
    negative_examples = [x for x, y in training_data if y == 0]
    
    print(f"✓ Loaded {get_time_patterns_count()} time patterns")
    print(f"✓ Positive examples: {len(positive_examples)}")
    print(f"✓ Negative examples: {len(negative_examples)}")
    print(f"✓ Total training examples: {len(training_data)}")
    print(f"✓ Sample patterns: {get_sample_time_patterns(5)}")
