#!/usr/bin/env python3
"""
Date Patterns Database for ML Training
Contains comprehensive date patterns from all timesheet formats
"""

# Date patterns data - positive examples (label = 1)
DATE_PATTERNS = [
    # ===== VISION API FORMATS =====
    # Period headers with newlines (most common in OCR)
    "Period\n2025-07-14 to 2025-07-20",
    "Period\n2025-08-04 to 2025-08-08", 
    "Period\n2024-12-30 to 2025-01-05",  # Year boundary crossing
    "Period\n2025-01-13 to 2025-01-19",
    "Period\n2025-02-10 to 2025-02-16",
    "Period\n2025-03-10 to 2025-03-16",
    "Period\n2025-04-07 to 2025-04-13",
    "Period\n2025-05-05 to 2025-05-11",
    "Period\n2025-06-02 to 2025-06-08",
    "Period\n2025-09-01 to 2025-09-07",
    "Period\n2025-10-06 to 2025-10-12",
    "Period\n2025-11-03 to 2025-11-09",
    "Period\n2025-12-01 to 2025-12-07",
    
    # Period headers without newlines
    "Period 2025-07-14 to 2025-07-20",
    "Period 2024-09-16 to 2024-09-22",
    "Period 2025-01-06 to 2025-01-12",
    "Period 2025-02-03 to 2025-02-09",
    "Period 2025-11-24 to 2025-11-30",  # Thanksgiving week
    "Period 2024-12-23 to 2024-12-29",  # Christmas week
    
    # Simple date ranges (no "Period" label)
    "2025-08-04 to 2025-08-08",
    "2024-11-25 to 2024-12-01",
    "2025-01-01 to 2025-01-07",  # New Year week
    "2025-07-01 to 2025-07-07",  # July 4th week
    "2025-05-26 to 2025-06-01",  # Memorial Day week
    "2025-09-01 to 2025-09-07",  # Labor Day week
    
    # ===== ANGELEE KUMARS / NAMED TIMESHEET FORMATS =====
    "timesheet for Jul 14 - Jul 20, 2025",
    "timesheet for Aug 5 - Aug 11, 2025",
    "timesheet for Sep 2 - Sep 8, 2025",
    "timesheet for Oct 7 - Oct 13, 2025", 
    "timesheet for Nov 4 - Nov 10, 2025",
    "timesheet for Dec 2 - Dec 8, 2025",
    "timesheet for Jan 6 - Jan 12, 2025",
    "timesheet for Feb 3 - Feb 9, 2025",
    "timesheet for Mar 3 - Mar 9, 2025",
    "timesheet for Apr 7 - Apr 13, 2025",
    "timesheet for May 5 - May 11, 2025",
    "timesheet for Jun 2 - Jun 8, 2025",
    
    # Alternative named formats
    "Timesheet Period: Jul 14 - Jul 20, 2025",
    "Timesheet Week: Aug 5 - Aug 11, 2025",
    "Pay Period: Sep 2 - Sep 8, 2025",
    
    # ===== AMN FLEX/SHIFTWISE FORMAT DATES =====
    # MM/DD/YYYY format (most common in AMN)
    "06/24/2025",
    "07/15/2025", 
    "08/10/2025",
    "09/05/2025",
    "10/12/2025",
    "11/08/2025",
    "12/15/2025",
    "01/20/2026",
    "02/18/2025",
    "03/25/2025",
    "04/22/2025",
    "05/19/2025",
    
    # With day abbreviations and shift markers
    "Tue AM 06/24/2025",
    "Mon PM 07/15/2025",
    "Wed AM 08/10/2025", 
    "Fri PM 09/05/2025",
    "Thu AM 10/12/2025",
    "Sat PM 11/08/2025",
    "Sun AM 12/15/2025",
    
    # Full day names with dates
    "Tuesday 06/24/2025",
    "Monday 07/15/2025",
    "Wednesday 08/10/2025",
    "Friday 09/05/2025",
    "Thursday 10/12/2025",
    "Saturday 11/08/2025",
    "Sunday 12/15/2025",
    
    # ===== MOBILE TIME CARD FORMAT DATES =====
    "May 4 - May 17 ( Current )",
    "Jun 15 - Jun 28 ( Current )",
    "Apr 1 - Apr 14 ( Current )",
    "Jul 8 - Jul 21 ( Current )",
    "Aug 12 - Aug 25 ( Current )",
    "Sep 9 - Sep 22 ( Current )",
    "Oct 14 - Oct 27 ( Current )",
    "Nov 11 - Nov 24 ( Current )",
    "Dec 9 - Dec 22 ( Current )",
    "Jan 13 - Jan 26 ( Current )",
    "Feb 10 - Feb 23 ( Current )", 
    "Mar 10 - Mar 23 ( Current )",
    
    # Without "Current" marker
    "May 4 - May 17",
    "Jun 15 - Jun 28",
    "Apr 1 - Apr 14",
    "Jul 8 - Jul 21",
    
    # ===== MEDEFIS FORMAT DATES (M/D/YYYY) =====
    # Single digit months/days
    "8/7/2024",
    "8/9/2024", 
    "8/15/2024",
    "8/16/2024",
    "8/17/2024",
    "5/6/2025",
    "1/1/2025",    # New Year
    "7/4/2025",    # July 4th
    "9/2/2024",    # Labor Day
    "2/14/2025",   # Valentine's Day
    "3/17/2025",   # St. Patrick's Day
    "4/22/2025",   # Earth Day
    "6/19/2025",   # Juneteenth
    "10/31/2024",  # Halloween
    "11/28/2024",  # Thanksgiving
    "12/25/2024",  # Christmas
    
    # Double digit variations
    "08/07/2024",
    "08/09/2024",
    "08/15/2024",
    "05/06/2025",
    "01/01/2025",
    "07/04/2025",
    "12/25/2024",
    
    # ===== TIME CARD REPORT FORMAT (Mwema style) =====
    # Full day names with full dates
    "Tuesday, May 6, 2025",
    "Wednesday, May 7, 2025",
    "Thursday, May 8, 2025",
    "Friday, May 9, 2025",
    "Saturday, May 10, 2025",
    "Sunday, May 11, 2025",
    "Monday, May 12, 2025",
    "Monday, December 30, 2024",
    "Tuesday, December 31, 2024",
    "Wednesday, January 1, 2025",
    "Thursday, January 2, 2025",
    "Friday, January 3, 2025",
    
    # Abbreviated day names
    "Tue, May 6, 2025",
    "Wed, May 7, 2025", 
    "Thu, May 8, 2025",
    "Fri, May 9, 2025",
    "Sat, May 10, 2025",
    "Sun, May 11, 2025",
    "Mon, May 12, 2025",
    
    # ===== TRADITIONAL TIMESHEET FORMATS =====
    # Week ending formats
    "Week Ending: 05/15/2024",
    "Week Ending: 12/29/2024",
    "Week Ending: 01/05/2025",
    "Week Ending: 06/30/2025",
    "Week Ending: 09/15/2025",
    "Week Ending: 11/22/2025",  # Thanksgiving week
    
    # Week of formats  
    "Week of: 07/14/2025",
    "Week of: 08/04/2025",
    "Week of: 12/23/2024",  # Christmas week
    "Week of: 01/01/2025",  # New Year week
    
    # Pay period formats
    "Pay Period: 08/01/2025 - 08/15/2025",
    "Pay Period: 09/16/2025 - 09/30/2025",
    "Pay Period: 01/01/2025 - 01/15/2025",
    "Pay Period: 12/16/2024 - 12/31/2024",
    "Payroll Period: 09/16/2025 to 09/30/2025",
    "Payroll Period: 01/01/2025 to 01/15/2025",
    
    # ===== ISO DATE FORMATS (YYYY-MM-DD) =====
    "2024-05-15",
    "2024-12-25",  # Christmas
    "2025-01-01",  # New Year
    "2025-07-04",  # July 4th
    "2025-12-25",  # Christmas
    "2024-11-28",  # Thanksgiving
    "2025-02-14",  # Valentine's Day
    "2025-03-17",  # St. Patrick's Day
    "2025-10-31",  # Halloween
    "2025-06-19",  # Juneteenth
    "2025-09-01",  # Labor Day
    "2025-05-26",  # Memorial Day
    
    # ===== US FORMAT WITH DASHES (MM-DD-YYYY) =====
    "07-14-2025",
    "12-25-2024",  # Christmas
    "01-01-2025",  # New Year
    "07-04-2025",  # July 4th
    "11-28-2024",  # Thanksgiving
    "02-14-2025",  # Valentine's Day
    "03-17-2025",  # St. Patrick's Day
    "10-31-2024",  # Halloween
    
    # ===== INTERNATIONAL DATE FORMATS =====
    # European format (DD/MM/YYYY)
    "14/07/2025",
    "25/12/2024",  # Christmas
    "01/01/2025",  # New Year
    "04/07/2025",  # July 4th (DD/MM)
    "28/11/2024",  # Thanksgiving (DD/MM)
    "14/02/2025",  # Valentine's Day (DD/MM)
    "17/03/2025",  # St. Patrick's Day (DD/MM)
    "31/10/2024",  # Halloween (DD/MM)
    
    # German format (DD.MM.YYYY) 
    "14.07.2025",
    "25.12.2024",  # Christmas
    "01.01.2025",  # New Year
    "04.07.2025",  # July 4th
    "28.11.2024",  # Thanksgiving
    "14.02.2025",  # Valentine's Day
    
    # Japanese format
    "2025年7月14日",
    "2024年12月25日",  # Christmas
    "2025年1月1日",    # New Year
    
    # French format
    "14 juillet 2025",
    "25 décembre 2024",  # Christmas
    "1er janvier 2025",  # New Year
    "4 juillet 2025",    # July 4th
    
    # ===== MONTH NAMES IN FULL =====
    "May 15, 2024",
    "December 25, 2024",  # Christmas
    "January 1, 2025",    # New Year
    "July 4, 2025",       # July 4th
    "November 28, 2024",  # Thanksgiving
    "February 14, 2025",  # Valentine's Day
    "March 17, 2025",     # St. Patrick's Day
    "October 31, 2024",   # Halloween
    "June 19, 2025",      # Juneteenth
    "September 1, 2025",  # Labor Day
    "May 26, 2025",       # Memorial Day
    
    # Alternative month formats
    "15 May 2024",
    "25 December 2024",
    "1 January 2025", 
    "4 July 2025",
    
    # ===== FISCAL YEAR AND QUARTERLY DATES =====
    "FY 2025",
    "FY2025",
    "Fiscal Year 2024-2025",
    "Fiscal Year 2025",
    "Q1 FY2025",
    "Q2 FY2025", 
    "Q3 FY2025",
    "Q4 FY2024",
    "Quarter 1, 2025",
    "Quarter 2, 2025",
    "Quarter 3, 2025",
    "Quarter 4, 2024",
    "1st Quarter 2025",
    "2nd Quarter 2025", 
    "3rd Quarter 2025",
    "4th Quarter 2024",
        # ===== ADDITIONAL FISCAL YEAR AND QUARTERLY DATES =====
        "FY 2023", "FY2023", "Fiscal Year 2022-2023", "Fiscal Year 2023",
        "Q1 FY2023", "Q2 FY2023", "Q3 FY2023", "Q4 FY2023",
        "Quarter 1, 2023", "Quarter 2, 2023", "Quarter 3, 2023", "Quarter 4, 2023",
        "1st Quarter 2023", "2nd Quarter 2023", "3rd Quarter 2023", "4th Quarter 2023",
        "FY 2024", "FY2024", "Fiscal Year 2023-2024", "Fiscal Year 2024",
        "Q1 FY2024", "Q2 FY2024", "Q3 FY2024", "Q4 FY2024",
        "Quarter 1, 2024", "Quarter 2, 2024", "Quarter 3, 2024", "Quarter 4, 2024",
        "1st Quarter 2024", "2nd Quarter 2024", "3rd Quarter 2024", "4th Quarter 2024",
    
    # ===== RELATIVE DATE EXPRESSIONS =====
    "This Week",
    "Last Week", 
    "Next Week",
    "Current Week",
    "Previous Week",
    "This Pay Period",
    "Last Pay Period",
    "Current Pay Period",
    "Bi-weekly Period",
    "Semi-monthly Period",
        # ===== ADDITIONAL RELATIVE DATE EXPRESSIONS =====
        "This Month", "Last Month", "Next Month", "Current Month", "Previous Month",
        "This Quarter", "Last Quarter", "Next Quarter", "Current Quarter", "Previous Quarter",
        "Year to Date", "Month to Date", "Quarter to Date",
    
    # ===== HOLIDAY AND SPECIAL DATES =====
    # US Federal Holidays
    "New Year's Day 2025",
    "Martin Luther King Jr. Day 2025",
    "Presidents' Day 2025", 
    "Memorial Day 2025",
    "Independence Day 2025",
    "Labor Day 2025",
    "Columbus Day 2025",
    "Veterans Day 2025",
    "Thanksgiving 2024",
    "Christmas Day 2024",
        
    # Religious holidays
    "Easter Sunday 2025",
    "Good Friday 2025",
    "Christmas Eve 2024",
    "New Year's Eve 2024",
    
    # ===== DATE RANGES WITH VARIOUS SEPARATORS =====
    # Dash separators
    "01/15/2025 - 01/21/2025",
    "02/01/2025 - 02/07/2025", 
    "03/01/2025 - 03/07/2025",
    # Additional dash ranges for 2023-2026
    "01/15/2023 - 01/21/2023", 
    "02/01/2023 - 02/07/2023", 
    "03/01/2023 - 03/07/2023",
    "01/15/2024 - 01/21/2024", 
    "02/01/2024 - 02/07/2024", 
    "03/01/2024 - 03/07/2024",
    "01/15/2026 - 01/21/2026", 
    "02/01/2026 - 02/07/2026", 
    "03/01/2026 - 03/07/2026",
    
    # "to" separators
    "01/15/2025 to 01/21/2025",
    "02/01/2025 to 02/07/2025",
    "03/01/2025 to 03/07/2025",
    # Additional "to" ranges for 2023-2026
    "01/15/2023 to 01/21/2023",
    "02/01/2023 to 02/07/2023", 
    "03/01/2023 to 03/07/2023",
    "01/15/2024 to 01/21/2024", 
    "02/01/2024 to 02/07/2024", 
    "03/01/2024 to 03/07/2024",
    "01/15/2026 to 01/21/2026", 
    "02/01/2026 to 02/07/2026", 
    "03/01/2026 to 03/07/2026",
    
    # "through" separators
    "01/15/2025 through 01/21/2025",
    "02/01/2025 through 02/07/2025",
    # Additional "through" ranges for 2023-2026
    "01/15/2023 through 01/21/2023", 
    "02/01/2023 through 02/07/2023",
    "01/15/2024 through 01/21/2024", 
    "02/01/2024 through 02/07/2024",
    "01/15/2026 through 01/21/2026", 
    "02/01/2026 through 02/07/2026",
    
    # ===== TIMESTAMPED DATES (with times) =====
    "2025-07-14 08:00:00",
    "2025-07-14T08:00:00",
    "2025-07-14 08:00:00.000",
    "2025-07-14T08:00:00Z",
    "2025-07-14T08:00:00-05:00",  # With timezone
    # Additional timestamped dates for 2023-2026
    "2023-07-14 08:00:00", 
    "2023-07-14T08:00:00", 
    "2023-07-14 08:00:00.000", 
    "2023-07-14T08:00:00Z", 
    "2023-07-14T08:00:00-05:00",
    "2024-07-14 08:00:00", 
    "2024-07-14T08:00:00", 
    "2024-07-14 08:00:00.000", 
    "2024-07-14T08:00:00Z", 
    "2024-07-14T08:00:00-05:00",
    "2026-07-14 08:00:00", 
    "2026-07-14T08:00:00", 
    "2026-07-14 08:00:00.000", 
    "2026-07-14T08:00:00Z", 
    "2026-07-14T08:00:00-05:00",
    
    # ===== UNIX AND EPOCH VARIATIONS =====
    "Week 29, 2025",  # ISO week numbers
    "Week 30, 2025",
    "Week 1, 2025",
    "Week 52, 2024",
    # Additional ISO week numbers for 2023-2026
    "Week 1, 2023", 
    "Week 52, 2023", 
    "Week 1, 2024", 
    "Week 52, 2024", 
    "Week 1, 2026", 
    "Week 52, 2026",
    
    # Day of year
    "Day 195, 2025",  # July 14th
    "Day 1, 2025",    # January 1st
    "Day 359, 2024",  # Christmas
    # Additional day of year for 2023-2026
    "Day 1, 2023", 
    "Day 195, 2023", 
    "Day 359, 2023",
    "Day 1, 2024", 
    "Day 195, 2024", 
    "Day 359, 2024",
    "Day 1, 2026", 
    "Day 195, 2026", 
    "Day 359, 2026",
]

# Negative examples for date classifier
DATE_NEGATIVE_EXAMPLES = [
    # Worker names
    "Worker",
    "John Smith",
    "Mary Johnson", 
    "Employee Name",
    "Staff Member",
    
    # Time entries (not dates)
    "Time In:",
    "Time Out:",
    "7:00 AM",
    "3:30 PM",
    "08:00 - 17:00",
    "1059-2325",
    "Meal Break",
    
    # Hours entries (not dates)
    "Hours:",
    "8.00",
    "12.00",
    "40.00",
    "Total Hours",
    "Regular Hours",
    "Overtime Hours",
    
    # Just day names (ambiguous)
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
    
    # Project and client info
    "Project Code",
    "Department",
    "Cost Center",
    "Client Name",
    "Location",
    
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
    "2025",    # Just year
    "07",      # Just month
    "14",      # Just day
    "12345",   # Random numbers
    "0.00",    # Decimal
    "100%",    # Percentage
]

def get_date_training_data():
    """Returns training data for date classifier"""
    training_data = []
    
    # Add positive examples (dates)
    for date_pattern in DATE_PATTERNS:
        training_data.append((date_pattern, 1))
    
    # Add negative examples (non-dates)
    for negative_example in DATE_NEGATIVE_EXAMPLES:
        training_data.append((negative_example, 0))
    
    return training_data

def get_date_patterns_count():
    """Returns the number of date patterns in the database"""
    return len(DATE_PATTERNS)

def get_sample_date_patterns(count=10):
    """Returns a sample of date patterns for testing"""
    return DATE_PATTERNS[:count]

if __name__ == "__main__":
    # Test the data loading
    training_data = get_date_training_data()
    positive_examples = [x for x, y in training_data if y == 1]
    negative_examples = [x for x, y in training_data if y == 0]
    
    print(f"✓ Loaded {get_date_patterns_count()} date patterns")
    print(f"✓ Positive examples: {len(positive_examples)}")
    print(f"✓ Negative examples: {len(negative_examples)}")
    print(f"✓ Total training examples: {len(training_data)}")
    print(f"✓ Sample patterns: {get_sample_date_patterns(5)}")
