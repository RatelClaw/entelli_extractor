# User 01 - Banking Sector Test Data

## Profile
- **Domain**: Banking & Financial Services
- **User Type**: Wealth Management Customer
- **Test Focus**: Customer segmentation and risk profiling

## Files Included
1. `customer_profile.json` - Personal and financial information
2. `transaction_data.csv` - Transaction history and patterns
3. `investment_preferences.json` - Investment goals and risk tolerance

## Request Parameters for API Testing

### Basic Request
```
user_id: banking_user_001
extraction_type: comprehensive
```

### With Custom Schema
```
desired_fields: {"customer_name":"string","age":"integer","income_bracket":"string","risk_profile":"string","investment_goals":"array"}
optional_fields: {"credit_score":"integer","marital_status":"string","dependents":"integer"}
```

## Expected Extraction
- Customer demographics
- Financial profile
- Investment preferences
- Risk assessment
- Account information