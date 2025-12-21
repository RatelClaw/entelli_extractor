# User 02 - Healthcare Sector Test Data

## Profile
- **Domain**: Healthcare & Medical Services
- **User Type**: Patient with Chronic Conditions
- **Test Focus**: Health risk assessment and care personalization

## Files Included
1. `patient_data.json` - Patient demographics and medical history
2. `medical_records.csv` - Visit history and treatments
3. `wellness_survey.json` - Lifestyle and wellness preferences

## Request Parameters for API Testing

### Basic Request
```
user_id: healthcare_patient_002
extraction_type: comprehensive
```

### With Healthcare Schema
```
desired_fields: {"patient_name":"string","age":"integer","medical_conditions":"array","medications":"array","lifestyle_factors":"object"}
optional_fields: {"insurance_provider":"string","emergency_contact":"string","allergies":"array"}
derived_fields: {"risk_level":{"description":"Health risk assessment","calculation":"high if len(medical_conditions) > 2 else moderate if len(medical_conditions) > 0 else low","source_fields":["medical_conditions"]}}
```

## Expected Extraction
- Patient demographics
- Medical conditions and medications
- Lifestyle factors
- Health risk assessment
- Care preferences