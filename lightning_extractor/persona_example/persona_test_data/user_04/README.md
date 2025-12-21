# User 04 - Education Sector Test Data

## Profile
- **Domain**: Education & E-Learning
- **User Type**: Professional Development Learner
- **Test Focus**: Learning path optimization and skill assessment

## Files Included
1. `student_profile.json` - Student demographics and learning goals
2. `course_progress.csv` - Course enrollment and completion data
3. `learning_analytics.json` - Learning behavior and engagement metrics

## Request Parameters for API Testing

### Basic Request
```
user_id: education_student_004
extraction_type: comprehensive
```

### With Education Schema
```
desired_fields: {"student_name":"string","age":"integer","learning_goals":"array","skill_level":"string","course_preferences":"array"}
optional_fields: {"education_background":"string","career_stage":"string","learning_style":"string"}
derived_fields: {"engagement_level":{"description":"Student engagement classification","calculation":"high if completion_rate > 0.8 else moderate if completion_rate > 0.5 else low","source_fields":["completion_rate"]}}
```

## Expected Extraction
- Student demographics
- Learning objectives and goals
- Skill assessments
- Course preferences
- Engagement patterns