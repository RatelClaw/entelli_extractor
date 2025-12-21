# Healthcare Sector - Dr. Martinez Test Request

## User Profile
- **User ID**: healthcare_dr_martinez_002
- **Domain**: Healthcare & Medical Services
- **Use Case**: Patient risk assessment and care planning

## Files to Upload
1. `patient_records.csv` - Patient demographics and medical history
2. `treatment_data.json` - Treatment protocols and medication information

## Request Body for Swagger

### Using Form Data (multipart/form-data)

```
user_id: healthcare_dr_martinez_002
extraction_type: comprehensive
desired_fields: {"patient_id":"string","age":"integer","medical_conditions":"array","medications":"array","lifestyle_factors":"object","treatment_history":"array"}
optional_fields: {"insurance_provider":"string","emergency_contact":"string","preferred_language":"string","allergies":"array","family_history":"array"}
derived_fields: {"risk_level":{"description":"Health risk assessment based on conditions and age","calculation":"high if len(medical_conditions) > 3 or age > 65 else moderate if len(medical_conditions) > 1 else low","source_fields":["medical_conditions","age"]},"age_group":{"description":"Patient age category for treatment protocols","calculation":"pediatric if age < 18 else adult if age < 65 else senior","source_fields":["age"]},"care_complexity":{"description":"Care complexity based on medications and conditions","calculation":"complex if len(medications) > 5 and len(medical_conditions) > 2 else standard","source_fields":["medications","medical_conditions"]}}
files: [Upload patient_records.csv and treatment_data.json]
```

## Expected Output Fields
- patient_id
- age
- medical_conditions (array)
- medications (array)
- lifestyle_factors (object)
- treatment_history (array)
- insurance_provider (optional)
- emergency_contact (optional)
- allergies (optional)
- family_history (optional)
- risk_level (derived)
- age_group (derived)
- care_complexity (derived)

## Test Objectives
1. Verify extraction of patient medical data
2. Test medical condition array parsing
3. Validate medication list extraction
4. Check lifestyle factor object structure
5. Ensure risk level calculation accuracy
6. Test age group classification
7. Validate care complexity assessment