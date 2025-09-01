#!/usr/bin/env python3
"""
Hours Patterns Database for ML Training  
Contains comprehensive hours patterns from all timesheet formats
"""

# Hours patterns data - positive examples (label = 1)
HOURS_PATTERNS = [
    # ===== VISION API FORMATS (from actual logs) =====
    # Standard labeled hours
    "Hours: 8.00",
    "Hours: 7.75",
    "Hours: 8.25", 
    "Hours: 9.50",
    "Hours: 10.00",
    "Hours: 6.75",
    "Hours: 12.00",
    "Hours: 4.50",
    "Hours: 0.00",    # No hours worked
    "Hours: 0.25",    # 15 minutes
    "Hours: 0.50",    # 30 minutes
    "Hours: 0.75",    # 45 minutes
    "Hours: 16.00",   # Double shift
    "Hours: 24.00",   # Full day
    
    # Multi-line totals (OCR format)
    "Tota\n8.00\n8.00\n8.00\n8.00\n8.00\n0.00\n0.00\n40.00",
    "Total\n8.00\n8.00\n8.00\n8.00\n8.00",
    "Hours\n8.00\n7.50\n8.25\n9.00\n8.25\n0.00\n0.00\n41.00",
    "Daily\n8.00\n8.00\n8.00\n8.00\n8.00",
    "Week\n40.00\n32.00\n36.00\n44.00\n40.00",
    
    # Column headers with hours
    "Hours\n8.00",
    "Hours\n12.00", 
    "Hours\n4.50",
    "Total\n40.00",
    "Total\n80.00",  # Bi-weekly
    
    # ===== ALEXIS BROOMES FORMAT (from actual logs) =====
    # Decimal hours (common in healthcare)
    "9.75",
    "10.0", 
    "9.25",
    "10.00",
    "8.75",
    "7.50",
    "11.25",
    "6.00",
    "12.50",
    "13.75",
    "14.00",
    "15.25",
    

    # Weekly totals
        "0.01", "0.10", "0.99", "1.01", "1.99", "2.01", "2.99", "3.01", "3.99", "4.01", "4.99", "5.01", "5.99", "6.01", "6.99", "7.01", "7.99", "8.01", "8.99", "9.01", "9.99", "10.01", "10.99", "11.01", "11.99", "12.01", "12.99", "13.01", "13.99", "14.01", "14.99", "15.01", "15.99", "16.01", "16.99", "17.01", "17.99", "18.01", "18.99", "19.01", "19.99", "20.01", "20.99", "21.01", "21.99", "22.01", "22.99", "23.01", "23.99", "24.01", "24.99", "25.01", "25.99", "26.01", "26.99", "27.01", "27.99", "28.01", "28.99", "29.01", "29.99", "30.01", "30.99", "31.01", "31.99", "32.01", "32.99", "33.01", "33.99", "34.01", "34.99", "35.01", "35.99", "36.01", "36.99", "37.01", "37.99", "38.01", "38.99", "39.01", "39.99", "40.01", "40.99", "41.01", "41.99", "42.01", "42.99", "43.01", "43.99", "44.01", "44.99", "45.01", "45.99", "46.01", "46.99", "47.01", "47.99", "48.01", "48.99", "49.01", "49.99", "50.01", "50.99", "51.01", "51.99", "52.01", "52.99", "53.01", "53.99", "54.01", "54.99", "55.01", "55.99", "56.01", "56.99", "57.01", "57.99", "58.01", "58.99", "59.01", "59.99", "60.01", "60.99", "61.01", "61.99", "62.01", "62.99", "63.01", "63.99", "64.01", "64.99", "65.01", "65.99", "66.01", "66.99", "67.01", "67.99", "68.01", "68.99", "69.01", "69.99", "70.01", "70.99", "71.01", "71.99", "72.01", "72.99", "73.01", "73.99", "74.01", "74.99", "75.01", "75.99", "76.01", "76.99", "77.01", "77.99", "78.01", "78.99", "79.01", "79.99", "80.01", "80.99", "81.01", "81.99", "82.01", "82.99", "83.01", "83.99", "84.01", "84.99", "85.01", "85.99", "86.01", "86.99", "87.01", "87.99", "88.01", "88.99", "89.01", "89.99", "90.01", "90.99", "91.01", "91.99", "92.01", "92.99", "93.01", "93.99", "94.01", "94.99", "95.01", "95.99", "96.01", "96.99", "97.01", "97.99", "98.01", "98.99", "99.01", "99.99",
        # International formats
        "8,01", "8,99", "12,01", "12,99", "24,01", "24,99", "40,01", "40,99", "80,01", "80,99",
        # Colon formats
        "8:01", "8:59", "12:01", "12:59", "24:01", "24:59", "40:01", "40:59", "80:01", "80:59",
        # Labeled fractional hours
        "Hours: 0.01", "Hours: 0.99", "Hours: 1.01", "Hours: 1.99", "Hours: 2.01", "Hours: 2.99", "Hours: 3.01", "Hours: 3.99", "Hours: 4.01", "Hours: 4.99", "Hours: 5.01", "Hours: 5.99", "Hours: 6.01", "Hours: 6.99", "Hours: 7.01", "Hours: 7.99", "Hours: 8.01", "Hours: 8.99", "Hours: 9.01", "Hours: 9.99", "Hours: 10.01", "Hours: 10.99", "Hours: 11.01", "Hours: 11.99", "Hours: 12.01", "Hours: 12.99", "Hours: 13.01", "Hours: 13.99", "Hours: 14.01", "Hours: 14.99", "Hours: 15.01", "Hours: 15.99", "Hours: 16.01", "Hours: 16.99", "Hours: 17.01", "Hours: 17.99", "Hours: 18.01", "Hours: 18.99", "Hours: 19.01", "Hours: 19.99", "Hours: 20.01", "Hours: 20.99", "Hours: 21.01", "Hours: 21.99", "Hours: 22.01", "Hours: 22.99", "Hours: 23.01", "Hours: 23.99", "Hours: 24.01", "Hours: 24.99", "Hours: 25.01", "Hours: 25.99", "Hours: 26.01", "Hours: 26.99", "Hours: 27.01", "Hours: 27.99", "Hours: 28.01", "Hours: 28.99", "Hours: 29.01", "Hours: 29.99", "Hours: 30.01", "Hours: 30.99", "Hours: 31.01", "Hours: 31.99", "Hours: 32.01", "Hours: 32.99", "Hours: 33.01", "Hours: 33.99", "Hours: 34.01", "Hours: 34.99", "Hours: 35.01", "Hours: 35.99", "Hours: 36.01", "Hours: 36.99", "Hours: 37.01", "Hours: 37.99", "Hours: 38.01", "Hours: 38.99", "Hours: 39.01", "Hours: 39.99", "Hours: 40.01", "Hours: 40.99", "Hours: 41.01", "Hours: 41.99", "Hours: 42.01", "Hours: 42.99", "Hours: 43.01", "Hours: 43.99", "Hours: 44.01", "Hours: 44.99", "Hours: 45.01", "Hours: 45.99", "Hours: 46.01", "Hours: 46.99", "Hours: 47.01", "Hours: 47.99", "Hours: 48.01", "Hours: 48.99", "Hours: 49.01", "Hours: 49.99", "Hours: 50.01", "Hours: 50.99", "Hours: 51.01", "Hours: 51.99", "Hours: 52.01", "Hours: 52.99", "Hours: 53.01", "Hours: 53.99", "Hours: 54.01", "Hours: 54.99", "Hours: 55.01", "Hours: 55.99", "Hours: 56.01", "Hours: 56.99", "Hours: 57.01", "Hours: 57.99", "Hours: 58.01", "Hours: 58.99", "Hours: 59.01", "Hours: 59.99", "Hours: 60.01", "Hours: 60.99", "Hours: 61.01", "Hours: 61.99", "Hours: 62.01", "Hours: 62.99", "Hours: 63.01", "Hours: 63.99", "Hours: 64.01", "Hours: 64.99", "Hours: 65.01", "Hours: 65.99", "Hours: 66.01", "Hours: 66.99", "Hours: 67.01", "Hours: 67.99", "Hours: 68.01", "Hours: 68.99", "Hours: 69.01", "Hours: 69.99", "Hours: 70.01", "Hours: 70.99", "Hours: 71.01", "Hours: 71.99", "Hours: 72.01", "Hours: 72.99", "Hours: 73.01", "Hours: 73.99", "Hours: 74.01", "Hours: 74.99", "Hours: 75.01", "Hours: 75.99", "Hours: 76.01", "Hours: 76.99", "Hours: 77.01", "Hours: 77.99", "Hours: 78.01", "Hours: 78.99", "Hours: 79.01", "Hours: 79.99", "Hours: 80.01", "Hours: 80.99", "Hours: 81.01", "Hours: 81.99", "Hours: 82.01", "Hours: 82.99", "Hours: 83.01", "Hours: 83.99", "Hours: 84.01", "Hours: 84.99", "Hours: 85.01", "Hours: 85.99", "Hours: 86.01", "Hours: 86.99", "Hours: 87.01", "Hours: 87.99", "Hours: 88.01", "Hours: 88.99", "Hours: 89.01", "Hours: 89.99", "Hours: 90.01", "Hours: 90.99", "Hours: 91.01", "Hours: 91.99", "Hours: 92.01", "Hours: 92.99", "Hours: 93.01", "Hours: 93.99", "Hours: 94.01", "Hours: 94.99", "Hours: 95.01", "Hours: 95.99", "Hours: 96.01", "Hours: 96.99", "Hours: 97.01", "Hours: 97.99", "Hours: 98.01", "Hours: 98.99", "Hours: 99.01", "Hours: 99.99",
    "39.0",      # Weekly total
    "40.0",      # Standard week
    "37.5",      # Partial week
    "42.25",     # Overtime week
    "35.75",     # Part-time week
    "80.0",      # Bi-weekly standard
    "84.5",      # Bi-weekly with overtime
    "75.25",     # Bi-weekly part-time
    
    # ===== FIELDGLASS FORMAT =====
    # Time Worked section patterns  
    "Time Worked 8.00 8.00 8.00 8.00 8.00 0.00 0.00 40.00",
    "Time Worked\n8.00",
    "Time Worked\n7.50",
    "Time Worked\n8.25",
    "Time Worked\n9.00",
    "Time Worked\n10.00",
    "Time Worked\n12.00",
    "Time Worked\n4.00",
    "Time Worked\n6.50",
    "Time Worked\n0.00",
    
    # Total section in Fieldglass
    "Tota 8.00 8.00 8.00 8.00 8.00 0.00 0.00 40.00",
    "Total 8.00 8.00 8.00 8.00 8.00 0.00 0.00 40.00", 
    "Total\n40.00",
    "Total\n37.50",
    "Total\n42.00",
    "Total\n35.75",
    "Total\n80.00",
    
    # Fieldglass specific day/hour patterns
    "Day 7-14 Mon 7-15 Tue 7-16 Wed 7-17 Thu 7-18 Fri",
    "8.00 8.00 8.00 8.00 8.00",
    "7.50 8.00 7.75 8.25 8.00",
    "Mon 8.00 Tue 8.00 Wed 8.00 Thu 8.00 Fri 8.00",
    
    # ===== AMN FLEX/SHIFTWISE FORMAT =====
    # Precise decimal hours
    "11.95",
    "8.50", 
    "12.25",
    "7.75",
    "10.5",
    "9.75",
    "13.00",
    "6.25",
    "14.50",
    "5.75",
    "16.00",
    "4.25",
    "18.75",
    "3.50",
    
    # Shift-based hours
    "8.0",       # Standard day
    "12.0",      # 12-hour shift
    "16.0",      # Double shift  
    "4.0",       # Half shift
    "6.0",       # 3/4 shift
    "10.0",      # Extended shift
    "2.0",       # Minimum shift
    "20.0",      # Very long shift
    "24.0",      # Full day coverage
    
    # ===== MEDEFIS FORMAT (with pipe separator) =====
    # Regular | Overtime format
    "8.00 | 0.00",    # Regular hours, no OT
    "8.00 | 2.00",    # Regular + 2 hours OT
    "8.00 | 4.00",    # Regular + 4 hours OT
    "12.00 | 0.00",   # 12 hours regular
    "12.00 | 4.00",   # 12 hours + 4 OT
    "10.50 | 1.50",   # 10.5 regular + 1.5 OT
    "6.00 | 0.00",    # Part-time
    "4.00 | 0.00",    # Half day
    "16.00 | 0.00",   # Long day
    "0.00 | 8.00",    # All overtime
    
    # Weekly totals with pipe
    "40.00 | 0.00",   # Standard week
    "40.00 | 10.00",  # Week with OT
    "32.00 | 0.00",   # Part-time week
    "72.00 | 8.00",   # Bi-weekly with OT
    "80.00 | 0.00",   # Bi-weekly standard
    "60.00 | 20.00",  # High overtime week
    
    # ===== MATTHEW SNEEDS FORMAT (decimal hours) =====
    # From actual logs - precise decimals
    "4.50",
    "8.00",
    "12.00", 
    "3.75",
    "6.25",
    "1.50",
    "2.25",
    "5.00",
    "7.25",
    "9.50",
    "11.00",
    "13.25",
    "14.75",
    "15.50",
    
    # ===== TIME WORKED SECTION HEADERS =====
    # Section identifiers
    "Time Worked",
    "Time Worked\n8.00\n8.00\n8.00",
    "Hours Worked",
    "Hours Worked\n12.00\n12.00\n0.00",
    "Total Time",
    "Total Time\n40.00",
    "Total Hours", 
    "Total Hours\n80.00",
    "Daily Hours",
    "Daily Hours\n8.00\n8.00\n8.00\n8.00\n8.00",
    "Weekly Hours",
    "Weekly Hours\n40.00\n36.00\n44.00",
    "Regular Time",
    "Regular Time\n40.00",
    "Overtime Hours",
    "Overtime Hours\n5.00",
    
    # ===== TRADITIONAL FORMATS =====
    # Text with hours
    "8.5 hrs",
    "worked 8.0 hours",
    "total: 40.0",
    "overtime: 2.5", 
    "regular: 37.5",
    "8 hrs",
    "10 hours",
    "12.5 hours",
    "worked 6 hours",
    "total of 44 hours",
    "overtime of 4 hours",
    "regular 40 hours",
    "double time: 8 hours",
    "holiday hours: 8.0",
    
    # Abbreviated formats
    "8h",
    "12h",
    "40h",
    "2.5h",
    "10.25h",
    "16h",
    "20h",
    "24h",
    
    # ===== DECIMAL HOUR VARIATIONS =====
    # 15-minute increments (0.25)
    "0.25",      # 15 minutes
    "0.50",      # 30 minutes  
    "0.75",      # 45 minutes
    "1.00",      # 1 hour
    "1.25",      # 1 hour 15 minutes
    "1.50",      # 1 hour 30 minutes
    "1.75",      # 1 hour 45 minutes
    "2.00",      # 2 hours
    "2.25",      # 2 hours 15 minutes
    "2.50",      # 2 hours 30 minutes
    "2.75",      # 2 hours 45 minutes
    "3.00",      # 3 hours
    "3.25",      # 3 hours 15 minutes
    "3.50",      # 3 hours 30 minutes
    "3.75",      # 3 hours 45 minutes
    "4.00",      # 4 hours
    
    # 10-minute increments (for systems using 0.17)
    "0.17",      # 10 minutes
    "0.33",      # 20 minutes
    "0.67",      # 40 minutes
    "0.83",      # 50 minutes
    "1.17",      # 1 hour 10 minutes
    "1.33",      # 1 hour 20 minutes
    "1.67",      # 1 hour 40 minutes
    "1.83",      # 1 hour 50 minutes
    
    # 6-minute increments (0.10) - common in legal/consulting
    "0.10",      # 6 minutes
    "0.20",      # 12 minutes
    "0.30",      # 18 minutes
    "0.40",      # 24 minutes
    "0.60",      # 36 minutes
    "0.70",      # 42 minutes
    "0.80",      # 48 minutes
    "0.90",      # 54 minutes
    "1.10",      # 1 hour 6 minutes
    "1.20",      # 1 hour 12 minutes
    "1.30",      # 1 hour 18 minutes
    "1.40",      # 1 hour 24 minutes
    
    # ===== STANDARD WORK PERIODS =====
    # Full-time standard
    "8.00",      # Standard day
    "40.00",     # Standard week
    "80.00",     # Bi-weekly standard
    "160.00",    # Monthly standard (4 weeks)
    "2080.00",   # Annual standard
    
    # Part-time common
    "4.00",      # Half day
    "6.00",      # 3/4 day
    "20.00",     # Part-time week
    "24.00",     # Part-time week
    "32.00",     # Part-time week
    "36.00",     # Part-time week
    
    # Overtime scenarios
    "44.00",     # Week with 4 hours OT
    "48.00",     # Week with 8 hours OT
    "50.00",     # Week with 10 hours OT
    "56.00",     # Week with 16 hours OT
    "60.00",     # Week with 20 hours OT
    "72.00",     # Week with 32 hours OT
    
    # ===== HEALTHCARE/24-HOUR OPERATIONS =====
    # 12-hour shifts
    "12.00",     # Standard 12-hour
    "12.25",     # 12 hours 15 minutes
    "12.50",     # 12 hours 30 minutes
    "12.75",     # 12 hours 45 minutes
    "13.00",     # 13 hours
    "36.00",     # Three 12-hour shifts
    "48.00",     # Four 12-hour shifts
    "60.00",     # Five 12-hour shifts
    
    # 8-hour shifts (3 per day)
    "8.00",      # Day shift
    "8.25",      # Day shift + 15 min
    "8.50",      # Day shift + 30 min
    "8.75",      # Day shift + 45 min
    "24.00",     # Three 8-hour shifts
    "32.00",     # Four 8-hour shifts
    "40.00",     # Five 8-hour shifts
    
    # ===== SPLIT SHIFTS AND IRREGULAR HOURS =====
    # Split shift totals
    "5.50",      # Morning split
    "3.25",      # Afternoon split
    "8.75",      # Combined split
    "2.00",      # Short coverage
    "1.50",      # Brief coverage
    "0.75",      # Minimum coverage
    
    # Call-in and emergency hours
    "2.50",      # Emergency call
    "4.25",      # Extended call
    "6.75",      # Long emergency
    "1.25",      # Brief emergency
    "3.00",      # Standard call-in
    "16.50",     # All-day emergency
    
    # ===== CONTRACTOR AND PROJECT HOURS =====
    # Project-based hours
    "15.75",     # Project work
    "22.50",     # Long project day
    "18.25",     # Extended project
    "9.00",      # Half project day
    "25.00",     # Very long project
    "30.50",     # Multi-day project total
    
    # Consulting hours (often in 0.25 increments)
    "7.25",      # Consulting day
    "3.50",      # Half consulting day
    "5.75",      # Partial consulting
    "11.25",     # Extended consulting
    "14.50",     # Long consulting day
    "19.75",     # Very long consulting
    
    # ===== SEASONAL AND TEMPORARY WORK =====
    # Peak season hours
    "14.00",     # Peak day
    "16.50",     # Very busy day
    "18.00",     # Extremely busy
    "70.00",     # Peak week
    "84.00",     # Maximum week
    "90.00",     # Extreme week
    
    # Temporary work
    "6.50",      # Temp assignment
    "4.75",      # Short temp work
    "10.25",     # Extended temp
    "28.00",     # Temp week
    "35.50",     # Extended temp week
    
    # ===== VACATION, SICK, AND PTO HOURS =====
    # Standard PTO increments
    "8.00 PTO",
    "4.00 Vacation", 
    "8.00 Sick",
    "8.00 Holiday",
    "8.00 Personal",
    "4.00 Bereavement",
    "8.00 Jury Duty",
    "2.00 Doctor Appointment",
    "1.00 Dental Appointment",
    "3.00 Training",
    "6.00 Conference",
    "8.00 Comp Time",
    "8.00 Floating Holiday",
    "4.00 Early Release",
    "2.50 Late Arrival",
    "1.50 Long Lunch",
    
    # Without labels (just the hours)
    "8.00",      # Standard PTO day
    "4.00",      # Half PTO day
    "2.00",      # PTO hours
    "1.00",      # Single PTO hour
    "0.50",      # 30 minutes PTO
    "12.00",     # Extended PTO
    
    # ===== ADVANCED DECIMAL PATTERNS =====
    # Extended 15-minute increments
    "5.25",      # 5 hours 15 minutes
    "5.50",      # 5 hours 30 minutes
    "5.75",      # 5 hours 45 minutes
    "6.25",      # 6 hours 15 minutes
    "6.50",      # 6 hours 30 minutes
    "6.75",      # 6 hours 45 minutes
    "7.25",      # 7 hours 15 minutes
    "7.50",      # 7 hours 30 minutes
    "7.75",      # 7 hours 45 minutes
    "8.25",      # 8 hours 15 minutes
    "8.50",      # 8 hours 30 minutes
    "8.75",      # 8 hours 45 minutes
    "9.25",      # 9 hours 15 minutes
    "9.50",      # 9 hours 30 minutes
    "9.75",      # 9 hours 45 minutes
    "10.25",     # 10 hours 15 minutes
    "10.50",     # 10 hours 30 minutes
    "10.75",     # 10 hours 45 minutes
    "11.25",     # 11 hours 15 minutes
    "11.50",     # 11 hours 30 minutes
    "11.75",     # 11 hours 45 minutes
    
    # Complex decimal hours (real scenarios)
    "13.50",     # 13.5 hours
    "14.25",     # 14.25 hours
    "15.75",     # 15.75 hours
    "17.00",     # 17 hours
    "17.50",     # 17.5 hours
    "19.25",     # 19.25 hours
    "21.00",     # 21 hours
    "22.75",     # 22.75 hours
    "26.00",     # 26 hours
    "28.50",     # 28.5 hours
    "31.25",     # 31.25 hours
    "33.75",     # 33.75 hours
    
    # ===== HEALTHCARE SPECIFIC PATTERNS =====
    # Nursing shift patterns
    "12.00 Day",     # 12-hour day shift
    "12.00 Night",   # 12-hour night shift
    "8.00 Days",     # 8-hour days
    "8.00 Evenings", # 8-hour evenings
    "8.00 Nights",   # 8-hour nights
    "4.00 Call",     # 4-hour call shift
    "16.00 Double",  # 16-hour double
    "6.00 PRN",      # 6-hour PRN
    "10.00 Float",   # 10-hour float
    
    # On-call and standby patterns
    "24.00 On-Call", # 24-hour on-call
    "12.00 Standby", # 12-hour standby
    "8.00 Backup",   # 8-hour backup
    "4.00 Coverage", # 4-hour coverage
    "2.00 Call-In",  # 2-hour call-in
    "1.00 Emergency",# 1-hour emergency
    "0.50 Quick Call", # 30-minute quick call
    
    # ===== RETAIL AND SERVICE PATTERNS =====
    # Retail shift patterns
    "5.00 Opening",  # 5-hour opening shift
    "6.00 Mid",      # 6-hour mid shift
    "4.50 Closing",  # 4.5-hour closing
    "3.25 Peak",     # 3.25-hour peak time
    "7.75 Full",     # 7.75-hour full shift
    "2.50 Rush",     # 2.5-hour rush coverage
    "9.25 Manager",  # 9.25-hour manager shift
    
    # Restaurant patterns
    "6.50 Breakfast", # 6.5-hour breakfast shift
    "8.25 Lunch",     # 8.25-hour lunch shift
    "7.00 Dinner",    # 7-hour dinner shift
    "4.75 Brunch",    # 4.75-hour brunch shift
    "5.25 Happy Hour",# 5.25-hour happy hour
    "3.00 Prep",      # 3-hour prep time
    "2.25 Cleanup",   # 2.25-hour cleanup
    "11.50 Double",   # 11.5-hour double shift
    
    # ===== MANUFACTURING AND WAREHOUSE =====
    # Manufacturing shifts
    "8.00 1st Shift", # 8-hour 1st shift
    "8.00 2nd Shift", # 8-hour 2nd shift
    "8.00 3rd Shift", # 8-hour 3rd shift
    "10.00 4/10",     # 10-hour 4-day schedule
    "12.00 3/12",     # 12-hour 3-day schedule
    "6.00 Weekend",   # 6-hour weekend shift
    "4.00 Maintenance", # 4-hour maintenance
    "2.00 Setup",     # 2-hour setup time
    "1.50 Breakdown", # 1.5-hour breakdown time
    
    # Warehouse patterns
    "9.50 Pick/Pack", # 9.5-hour pick/pack
    "7.25 Receiving", # 7.25-hour receiving
    "6.75 Shipping",  # 6.75-hour shipping
    "5.50 Inventory", # 5.5-hour inventory
    "8.50 Loading",   # 8.5-hour loading
    "4.25 Unloading", # 4.25-hour unloading
    "11.75 Peak Season", # 11.75-hour peak
    
    # ===== CONSTRUCTION AND TRADES =====
    # Construction patterns
    "10.00 Regular",  # 10-hour regular day
    "12.00 Long Day", # 12-hour long day
    "14.00 Extended", # 14-hour extended day
    "6.00 Half Day",  # 6-hour half day
    "8.50 Standard",  # 8.5-hour standard
    "16.00 Overtime", # 16-hour with OT
    "7.75 Weather",   # 7.75-hour weather day
    "9.25 Weekend",   # 9.25-hour weekend
    
    # Trade-specific patterns
    "8.25 Electrical", # 8.25-hour electrical
    "9.75 Plumbing",   # 9.75-hour plumbing
    "11.00 HVAC",      # 11-hour HVAC
    "7.50 Carpentry",  # 7.5-hour carpentry
    "6.25 Painting",   # 6.25-hour painting
    "10.50 Roofing",   # 10.5-hour roofing
    "8.75 Concrete",   # 8.75-hour concrete
    
    # ===== TRANSPORTATION PATTERNS =====
    # Trucking patterns
    "11.00 Driving",   # 11-hour driving
    "14.00 On Duty",   # 14-hour on duty
    "10.00 Rest",      # 10-hour rest
    "8.00 Loading",    # 8-hour loading
    "6.50 Inspection", # 6.5-hour inspection
    "3.25 Fueling",    # 3.25-hour fueling
    "2.75 Paperwork",  # 2.75-hour paperwork
    "9.50 Local",      # 9.5-hour local
    "13.25 Long Haul", # 13.25-hour long haul
    
    # Aviation patterns
    "8.00 Flight Time", # 8-hour flight time
    "12.00 Duty Time",  # 12-hour duty time
    "4.50 Ground Time", # 4.5-hour ground time
    "2.25 Pre-flight",  # 2.25-hour pre-flight
    "1.75 Post-flight", # 1.75-hour post-flight
    "6.75 Layover",     # 6.75-hour layover
    
    # ===== EDUCATION PATTERNS =====
    # Teaching patterns
    "7.50 Instruction", # 7.5-hour instruction
    "2.00 Planning",    # 2-hour planning
    "1.50 Grading",     # 1.5-hour grading
    "3.25 Meetings",    # 3.25-hour meetings
    "4.75 Training",    # 4.75-hour training
    "6.00 Conference",  # 6-hour conference
    "8.25 Full Day",    # 8.25-hour full day
    "5.50 Half Day",    # 5.5-hour half day
    
    # ===== SECURITY AND SAFETY PATTERNS =====
    # Security shifts
    "8.00 Day Watch",   # 8-hour day watch
    "8.00 Evening Watch", # 8-hour evening
    "8.00 Night Watch", # 8-hour night watch
    "12.00 Extended",   # 12-hour extended
    "4.00 Relief",      # 4-hour relief
    "6.00 Weekend",     # 6-hour weekend
    "10.00 Special Event", # 10-hour special
    "2.00 Patrol",      # 2-hour patrol
    
    # ===== TECHNOLOGY AND IT PATTERNS =====
    # IT support patterns
    "8.50 Help Desk",   # 8.5-hour help desk
    "9.25 Development", # 9.25-hour development
    "6.75 Testing",     # 6.75-hour testing
    "4.50 Deployment", # 4.5-hour deployment
    "12.25 Migration", # 12.25-hour migration
    "16.50 Emergency", # 16.5-hour emergency
    "7.00 Maintenance", # 7-hour maintenance
    "5.25 Training",   # 5.25-hour training
    
    # ===== FLEXIBLE WORK PATTERNS =====
    # Remote work patterns
    "6.50 Remote",     # 6.5-hour remote
    "4.25 Hybrid",     # 4.25-hour hybrid
    "9.75 Home Office", # 9.75-hour home office
    "3.50 Video Calls", # 3.5-hour video calls
    "2.75 Admin",      # 2.75-hour admin
    "5.00 Project Work", # 5-hour project work
    
    # Flex time patterns
    "7.25 Early Start", # 7.25-hour early start
    "8.75 Late Start",  # 8.75-hour late start
    "6.00 Compressed", # 6-hour compressed
    "4.50 Split Shift", # 4.5-hour split
    "10.25 Four-Ten",  # 10.25-hour 4-day
    "9.00 Nine-Eighty", # 9-hour 9/80
    
    # ===== EXTREME AND UNUSUAL PATTERNS =====
    # Very long shifts
    "18.00",     # 18-hour shift
    "20.25",     # 20.25-hour shift
    "22.50",     # 22.5-hour shift
    "24.00",     # 24-hour shift
    "26.75",     # 26.75-hour shift
    "30.00",     # 30-hour shift
    "36.00",     # 36-hour shift
    "48.00",     # 48-hour shift
    "72.00",     # 72-hour shift
    
    # Very short shifts
    "0.25",      # 15 minutes
    "0.33",      # 20 minutes
    "0.42",      # 25 minutes
    "0.58",      # 35 minutes
    "0.67",      # 40 minutes
    "0.83",      # 50 minutes
    "0.92",      # 55 minutes
    "1.08",      # 65 minutes
    "1.17",      # 70 minutes
    "1.33",      # 80 minutes
    "1.42",      # 85 minutes
    "1.58",      # 95 minutes
    
    # ===== INTERNATIONAL HOUR FORMATS =====
    # European formats
    "8,00",      # European decimal separator
    "8,25",      # 8.25 with comma
    "8,50",      # 8.5 with comma
    "8,75",      # 8.75 with comma
    "40,00",     # 40 hours with comma
    "12,50",     # 12.5 with comma
    
    # Alternative separators
    "8:00",      # Colon separator (8.00)
    "8:30",      # Colon separator (8.5)
    "8:15",      # Colon separator (8.25)
    "8:45",      # Colon separator (8.75)
    "40:00",     # 40 hours with colon
    
    # ===== WEEKLY AND BI-WEEKLY TOTALS =====
    # Standard weekly totals
    "35.00",     # 35-hour week
    "37.50",     # 37.5-hour week
    "38.75",     # 38.75-hour week
    "39.25",     # 39.25-hour week
    "40.75",     # 40.75-hour week
    "41.50",     # 41.5-hour week
    "42.75",     # 42.75-hour week
    "43.25",     # 43.25-hour week
    "45.50",     # 45.5-hour week
    "47.75",     # 47.75-hour week
    "50.25",     # 50.25-hour week
    "52.50",     # 52.5-hour week
    "55.75",     # 55.75-hour week
    "58.00",     # 58-hour week
    "60.25",     # 60.25-hour week
    "65.50",     # 65.5-hour week
    "70.75",     # 70.75-hour week
    
    # Bi-weekly totals
    "75.50",     # Bi-weekly 75.5
    "78.25",     # Bi-weekly 78.25
    "82.75",     # Bi-weekly 82.75
    "85.00",     # Bi-weekly 85
    "88.50",     # Bi-weekly 88.5
    "92.25",     # Bi-weekly 92.25
    "95.75",     # Bi-weekly 95.75
    "100.00",    # Bi-weekly 100
    "105.50",    # Bi-weekly 105.5
    "110.25",    # Bi-weekly 110.25
    "115.75",    # Bi-weekly 115.75
    "120.00",    # Bi-weekly 120
    
    # ===== MONTHLY AND ANNUAL PATTERNS =====
    # Monthly totals
    "160.00",    # Standard monthly (4 weeks)
    "168.75",    # Monthly with some OT
    "175.50",    # Higher monthly
    "180.25",    # Monthly 180.25
    "190.00",    # Monthly 190
    "200.75",    # Monthly 200.75
    "220.50",    # High monthly
    "240.25",    # Very high monthly
    
    # Annual patterns
    "2000.00",   # Annual 2000
    "2080.00",   # Standard annual
    "2160.00",   # Annual 2160
    "2240.00",   # Annual 2240
    "2320.00",   # Annual 2320
    "2400.00",   # Annual 2400
    "2500.00",   # Annual 2500
    "2600.00",   # Annual 2600
]

# Negative examples for hours classifier
HOURS_NEGATIVE_EXAMPLES = [
    # Worker names
    "Worker",
    "John Smith",
    "Mary Johnson", 
    "Employee Name",
    "Staff Member",
    "Branch, Jordan",
    "Employee ID",
    "First Name",
    "Last Name",
    "Full Name",
    "Manager",
    "Supervisor",
    "Team Lead",
    "Director",
    "VP",
    "CEO",
    "President",
    
    # FIELDGLASS LARGE NUMBERS (NOT HOURS)
    "1080978",      # Billable codes
    "ALUSWK00003935",  # Worker IDs
    "ALUSTS00117823",  # Time sheet IDs
    "ALUSJP00005313",  # Job posting IDs  
    "1650",         # Business unit codes
    "2025",         # Years
    "34.69",        # Bill rates (too high for hours)
    "30.00",        # Pay rates (too high for hours)
    "1200.00",      # Dollar amounts
    "1387.60",      # Dollar amounts
    "00003935",     # ID numbers
    "00117823",     # ID numbers
    "00005313",     # ID numbers
    
    # Time entries (not hours)
    "Time In:",
    "Time Out:",
    "7:00 AM",      # Times, not hours
    "3:30 PM",
    "08:00 - 17:00",
    "1059-2325",
    "Meal Break",
    "Break Start:",
    "Clock In:",
    "Clock Out:",
    "Start Time:",
    "End Time:",
    "Lunch:",
    "Break:",
    "Arrival:",
    "Departure:",
    "Check In:",
    "Check Out:",
    "Punch In:",
    "Punch Out:",
    "12:30 PM",
    "6:45 AM",
    "11:15 PM",
    "2:20 AM",
    "5:55 PM",
    "9:10 AM",
    "1:35 PM",
    "4:25 PM",
    "10:50 AM",
    "3:05 PM",
    
    # Date entries (not hours)
    "Period",
    "2025-07-14",
    "07/15/2025",
    "May 15, 2024",
    "Week Ending",
    "Pay Period",
    "timesheet for",
    "Tuesday, May 6",
    "Week of:",
    "Monday, July 14",
    "Friday, December 25",
    "January 1, 2025",
    "03/17/2025",
    "12-25-2024",
    "2024-12-31",
    "Week Ending: 12/29/2024",
    "Pay Period: 01/01/2025 - 01/15/2025",
    "Fiscal Year 2025",
    "Q1 2025",
    "1st Quarter",
    "Year End",
    "Month End",
    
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
    "Weekday",
    "Weekend",
    "Weekdays",
    "Weekends",
    "Business Day",
    "Holiday",
    "Work Day",
    
    # Pay codes and categories (not hour amounts)
    "Regular Time",
    "Overtime",
    "Holiday Pay",
    "Vacation",
    "Sick Leave", 
    "Personal Time",
    "Comp Time",
    "PTO",
    "Holiday",
    "Double Time",
    "Premium Pay",
    "Shift Differential",
    "Night Differential",
    "Weekend Premium",
    "Hazard Pay",
    "On-Call Pay",
    "Standby Pay",
    "Call-In Pay",
    "Bonus",
    "Commission",
    "Incentive",
    "Per Diem",
    "Mileage",
    "Reimbursement",
    "Allowance",
    "Benefits",
    "Insurance",
    "Retirement",
    "401K",
    "Pension",
    
    # Project and client info
    "Project Code",
    "Department",
    "Cost Center", 
    "Client Name",
    "Location",
    "Job Site",
    "Task Code",
    "Activity",
    "Work Order",
    "Job Number",
    "Project ID",
    "Client ID",
    "Account",
    "Contract",
    "Purchase Order",
    "Invoice",
    "Bill Code",
    "Charge Code",
    "GL Code",
    "Phase",
    "Task",
    "Milestone",
    "Deliverable",
    
    # General text
    "Description",
    "Notes",
    "Comments",
    "Summary",
    "Report",
    "Timesheet",
    "Employee", 
    "Supervisor",
    "Approved",
    "Submitted",
    "Pending",
    "Draft",
    "Final",
    "Complete",
    "Incomplete",
    "In Progress",
    "Review",
    "Rejected",
    "Cancelled",
    "Deleted",
    "Modified",
    "Updated",
    "Created",
    "Saved",
    "Exported",
    "Imported",
    "Printed",
    "Emailed",
    "Faxed",
    "Scanned",
    
    # Monetary amounts (not hours)
    "$15.00",        # Hourly rates
    "$25.50",
    "$30.00/hr", 
    "Rate: $20.00",
    "Hourly: $18.50",
    "$1,200.00",     # Total pay
    "$2,500.50",     # Salary
    "Gross Pay",
    "Net Pay",
    "Base Pay",
    "Regular Pay",
    "Overtime Pay",
    "Total Pay",
    "Deductions",
    "Taxes",
    "Federal Tax",
    "State Tax",
    "Social Security",
    "Medicare",
    "401K Contribution",
    "Health Insurance",
    "Dental Insurance",
    "Vision Insurance",
    "Life Insurance",
    "Disability Insurance",
    "Union Dues",
    "Parking",
    "Meals",
    "$45.75",
    "$67.25",
    "$89.50",
    "$123.00",
    "$456.75",
    "$789.25",
    "$1,234.50",
    "$5,678.00",
    
    # Percentages and other numbers
    "100%",          # Percentage
    "50%",
    "75%",
    "25%",
    "90%",
    "80%",
    "60%",
    "40%",
    "30%",
    "20%",
    "10%",
    "5%",
    "95%",
    "85%",
    "65%",
    "35%",
    "15%",
    "2025",          # Year
    "2024",
    "2026",
    "2023",
    "12345",         # ID numbers
    "67890",
    "ABC123",        # Alphanumeric codes
    "XYZ789",
    "DEF456",
    "Version 2.0",   # Version numbers
    "Version 1.5",
    "Build 123",
    "Release 2.1",
    "Update 3.0",
    
    # Units that aren't hours
    "8 miles",       # Distance
    "12 lbs",        # Weight  
    "5 ft",          # Height
    "10 degrees",    # Temperature
    "3 items",       # Quantity
    "15 minutes",    # Time duration (not hour decimals)
    "30 seconds",    # Time duration
    "45 minutes",
    "90 minutes",
    "120 minutes",
    "2 hours and 30 minutes",  # Text format
    "3 hours and 45 minutes",
    "1 hour and 15 minutes",
    "5 kilometers",
    "10 meters",
    "25 yards",
    "50 feet",
    "100 inches",
    "20 pounds",
    "35 kilograms",
    "75 degrees",
    "32 degrees Fahrenheit",
    "100 degrees Celsius",
    "50 MPH",
    "25 KPH",
    "1000 RPM",
    "500 PSI",
    "12 volts",
    "110 watts",
    "15 amps",
    "220 ohms",
    
    # Tables and formatting
    "Row 1",
    "Row 2",
    "Row 3",
    "Column A",
    "Column B",
    "Column C",
    "Cell B2",
    "Cell A1",
    "Cell C3",
    "Page 1",
    "Page 2",
    "Section 2",
    "Section A",
    "Chapter 1",
    "Appendix",
    "Header",
    "Footer",
    "Title",
    "Subtitle",
    "Label",
    "Caption",
    "Total",         # Just the word
    "Subtotal",      # Just the word
    "Grand Total",   # Just the word
    "Sum",
    "Average",
    "Mean",
    "Median",
    "Mode",
    "Maximum",
    "Minimum",
    "Count",
    "Quantity",
    "Amount",
    "Value",
    "Number",
    "Index",
    "Rank",
    "Score",
    "Grade",
    "Level",
    "Class",
    "Type",
    "Category",
    "Group",
    "Set",
    "List",
    "Array",
    "Table",
    "Matrix",
    "Grid",
    
    # Status indicators
    "Complete",
    "Incomplete",
    "In Progress", 
    "Pending Review",
    "Approved",
    "Rejected",
    "Draft",
    "Final",
    "Submitted",
    "Saved",
    "Active",
    "Inactive",
    "Enabled",
    "Disabled",
    "Open",
    "Closed",
    "Started",
    "Finished",
    "Paused",
    "Stopped",
    "Running",
    "Waiting",
    "Ready",
    "Busy",
    "Available",
    "Unavailable",
    "Online",
    "Offline",
    "Connected",
    "Disconnected",
    "Success",
    "Failed",
    "Error",
    "Warning",
    "Info",
    "Debug",
    "Trace",
    
    # Technical terms
    "Database",
    "Server",
    "Client",
    "Network",
    "Internet",
    "Website",
    "Application",
    "Software",
    "Hardware",
    "System",
    "Platform",
    "Framework",
    "Library",
    "Module",
    "Component",
    "Service",
    "API",
    "URL",
    "URI",
    "HTTP",
    "HTTPS",
    "FTP",
    "SSH",
    "SSL",
    "TLS",
    "TCP",
    "UDP",
    "IP",
    "DNS",
    "DHCP",
    "VPN",
    "LAN",
    "WAN",
    "WiFi",
    "Bluetooth",
    "USB",
    "HDMI",
    "VGA",
    "DVI",
    "RGB",
    "CMYK",
    "PDF",
    "DOC",
    "XLS",
    "PPT",
    "TXT",
    "CSV",
    "XML",
    "JSON",
    "HTML",
    "CSS",
    "JavaScript",
    "Python",
    "Java",
    "C++",
    "SQL",
    
    # Business terms
    "Revenue",
    "Profit",
    "Loss",
    "Margin",
    "ROI",
    "KPI",
    "SLA",
    "CRM",
    "ERP",
    "HR",
    "IT",
    "QA",
    "QC",
    "R&D",
    "Marketing",
    "Sales",
    "Operations",
    "Finance",
    "Accounting",
    "Legal",
    "Compliance",
    "Audit",
    "Risk",
    "Security",
    "Privacy",
    "Policy",
    "Procedure",
    "Process",
    "Workflow",
    "Standard",
    "Guideline",
    "Best Practice",
    "Benchmark",
    "Metric",
    "Target",
    "Goal",
    "Objective",
    "Strategy",
    "Tactic",
    "Plan",
    "Budget",
    "Forecast",
    "Projection",
    "Estimate",
    "Quote",
    "Proposal",
    "Contract",
    "Agreement",
    "License",
    "Patent",
    "Trademark",
    "Copyright",
    "Intellectual Property",
    
    # Product and inventory terms
    "SKU",
    "Barcode",
    "QR Code",
    "Serial Number",
    "Model Number",
    "Part Number",
    "Lot Number",
    "Batch Number",
    "Expiration Date",
    "Manufacturing Date",
    "Warranty",
    "Recall",
    "Defect",
    "Quality",
    "Inspection",
    "Testing",
    "Certification",
    "Specification",
    "Requirement",
    "Feature",
    "Function",
    "Capability",
    "Performance",
    "Efficiency",
    "Reliability",
    "Durability",
    "Usability",
    "Accessibility",
    "Compatibility",
    "Interoperability",
    "Scalability",
    "Maintainability",
    "Sustainability",
]

def get_hours_training_data():
    """Returns training data for hours classifier"""
    training_data = []
    
    # Add positive examples (hours)
    for hours_pattern in HOURS_PATTERNS:
        training_data.append((hours_pattern, 1))
    
    # Add negative examples (non-hours)
    for negative_example in HOURS_NEGATIVE_EXAMPLES:
        training_data.append((negative_example, 0))
    
    return training_data

def get_hours_patterns_count():
    """Returns the number of hours patterns in the database"""
    return len(HOURS_PATTERNS)

def get_sample_hours_patterns(count=10):
    """Returns a sample of hours patterns for testing"""
    return HOURS_PATTERNS[:count]

if __name__ == "__main__":
    # Test the data loading
    training_data = get_hours_training_data()
    positive_examples = [x for x, y in training_data if y == 1]
    negative_examples = [x for x, y in training_data if y == 0]
    
    print(f"✓ Loaded {get_hours_patterns_count()} hours patterns")
    print(f"✓ Positive examples: {len(positive_examples)}")
    print(f"✓ Negative examples: {len(negative_examples)}")
    print(f"✓ Total training examples: {len(training_data)}")
    print(f"✓ Sample patterns: {get_sample_hours_patterns(5)}")
