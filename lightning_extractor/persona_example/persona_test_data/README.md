# 🧪 Persona Test Data Collection

This folder contains comprehensive test data for different user personas across various industry sectors. Each user folder includes sample files and API request parameters for testing the Lightning Extractor persona extraction capabilities.

## 📁 Test Users Overview

### User 01 - Banking & Financial Services
- **Profile**: Wealth Management Customer (Robert Johnson, 45)
- **Files**: Customer profile, transaction data, investment preferences
- **Focus**: Customer segmentation, risk profiling, investment analysis

### User 02 - Healthcare & Medical Services  
- **Profile**: Patient with Chronic Conditions (Maria Hernandez, 34)
- **Files**: Patient data, medical records, wellness survey
- **Focus**: Health risk assessment, care personalization, treatment optimization

### User 03 - E-Commerce & Retail
- **Profile**: Frequent Online Shopper (Alex Chen, 28)
- **Files**: Customer profile, purchase history, engagement data
- **Focus**: Customer behavior analysis, personalization, value segmentation

### User 04 - Education & E-Learning
- **Profile**: Professional Development Learner (Priya Patel, 26)
- **Files**: Student profile, course progress, learning analytics
- **Focus**: Learning path optimization, skill assessment, engagement tracking

### User 05 - Travel & Hospitality
- **Profile**: Frequent Business Traveler (David Kim, 38)
- **Files**: Traveler profile, booking history, loyalty data
- **Focus**: Travel preference analysis, personalized recommendations, loyalty optimization

## 🚀 How to Test

### 1. Choose a User
Navigate to any user folder (user_01 through user_05)

### 2. Upload Files via API
Use the Swagger interface at `http://localhost:8001/docs` to upload the files from the chosen user folder

### 3. Basic API Request Parameters
```
user_id: [domain]_[user_type]_[number] (e.g., banking_user_001)
extraction_type: comprehensive
files: [Upload all files from the user folder]
```

### 4. Advanced Testing with Custom Schemas
Each user folder's README contains specific schema examples for that domain

## 📊 Expected Outcomes

### Banking (User 01)
- Customer segmentation (premium/standard)
- Risk profiling (conservative/moderate/aggressive)
- Investment goal analysis
- Financial product recommendations

### Healthcare (User 02)
- Health risk assessment (low/moderate/high)
- Care preference analysis
- Treatment personalization
- Wellness program recommendations

### E-Commerce (User 03)
- Customer value classification (high_value/regular)
- Purchase behavior patterns
- Product recommendation insights
- Engagement level assessment

### Education (User 04)
- Learning engagement classification (high/moderate/low)
- Skill gap analysis
- Course recommendation optimization
- Progress tracking insights

### Travel (User 05)
- Traveler segmentation (business/leisure)
- Destination preference analysis
- Loyalty program optimization
- Booking behavior insights

## 🔧 API Testing Tips

1. **Start Simple**: Begin with basic extraction_type before adding custom schemas
2. **File Formats**: Test with different file types (JSON, CSV) to verify parsing
3. **Schema Validation**: Use the provided schemas to test custom field extraction
4. **Derived Fields**: Test calculated fields to ensure logic works correctly
5. **Error Handling**: Try invalid schemas or missing files to test robustness

## 📝 Request Body Examples

### Basic Request (Form Data)
```
user_id: banking_user_001
extraction_type: comprehensive
files: [customer_profile.json, transaction_data.csv, investment_preferences.json]
```

### Advanced Request with Custom Schema
```
user_id: healthcare_patient_002
extraction_type: comprehensive
desired_fields: {"patient_name":"string","age":"integer","medical_conditions":"array"}
optional_fields: {"insurance_provider":"string","allergies":"array"}
derived_fields: {"risk_level":{"description":"Health risk assessment","calculation":"high if len(medical_conditions) > 2 else low","source_fields":["medical_conditions"]}}
files: [patient_data.json, medical_records.csv, wellness_survey.json]
```

## 🎯 Testing Checklist

- [ ] Test basic extraction for each user type
- [ ] Verify custom schema functionality
- [ ] Test derived field calculations
- [ ] Validate file format parsing (JSON, CSV)
- [ ] Check error handling with invalid inputs
- [ ] Verify industry-specific field extraction
- [ ] Test optional vs required field handling
- [ ] Validate output format consistency

Happy testing! 🚀