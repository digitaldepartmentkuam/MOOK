import pandas as pd
import io

# Load the User Data
users_df = pd.read_csv('to_register_all.csv')

# Load the Course Data (Assuming no header based on file inspection)
# Column 0 = Group Name, Column 1 = Course Shortname
courses_df = pd.read_csv('Рабочие_списки_moodle_2025-2026_учебный_год.csv', header=None)

# Standardize headers and strip whitespace to ensure matching works
users_df.columns = users_df.columns.str.strip()
users_df['cohort1'] = users_df['cohort1'].astype(str).str.strip()
users_df['username'] = users_df['username'].astype(str).str.strip()

courses_df[0] = courses_df[0].astype(str).str.strip() # Group Column
courses_df[1] = courses_df[1].astype(str).str.strip() # Course Shortname Column

# 1. Create a dictionary mapping Groups to a LIST of Courses
# This handles the "group meets multiple times" requirement
group_to_courses_map = courses_df.groupby(0)[1].apply(list).to_dict()

# 2. Build the final rows for Moodle
final_data = []

for index, row in users_df.iterrows():
    username = row['username']
    user_group = row['cohort1']
    
    # Retrieve the list of courses for this user's group
    courses_for_student = group_to_courses_map.get(user_group, [])
    
    # If the student's group has courses assigned, create a row
    if courses_for_student:
        student_row = {'username': username}
        
        # Iterate through the courses and add them as course1, course2, etc.
        for i, course_shortname in enumerate(courses_for_student):
            num = i + 1
            student_row[f'course{num}'] = course_shortname
            student_row[f'group{num}'] = user_group  # Assign to group within course
            student_row[f'role{num}'] = 'student'
            
        final_data.append(student_row)

# 3. Convert to DataFrame
final_df = pd.DataFrame(final_data)

# 4. Save to CSV
output_filename = 'moodle_mass_enrollment.csv'
final_df.to_csv(output_filename, index=False, encoding='utf-8')

print(f"Processing complete. {len(final_df)} students prepared for enrollment.")