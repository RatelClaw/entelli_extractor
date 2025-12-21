# Banking Sector - John Smith Test Request

## User Profile
- **User ID**: banking_user_john_001
- **Domain**: Banking & Financial Services
- **Use Case**: Wealth management customer segmentation

## Files to Upload
1. `customer_data.csv` - Customer demographic and account information
2. `transaction_history.json` - Transaction patterns and investment preferences

## Request Body for Swagger

### Using Form Data (multipart/form-data)

```
user_id: banking_user_john_001
extraction_type: comprehensive
desired_fields: {"customer_name":"string","age":"integer","income_bracket":"string","risk_profile":"string","investment_goals":"array","financial_products":"array"}
optional_fields: {"credit_score":"integer","existing_accounts":"array","preferred_contact_method":"string","marital_status":"string","dependents":"integer"}
derived_fields: {"customer_segment":{"description":"Customer segment classification based on income and age","calculation":"premium if income_bracket == high and age > 35 else standard","source_fields":["income_bracket","age"]},"risk_category":{"description":"Investment risk category based on age","calculation":"conservative if age > 50 else moderate if age > 30 else aggressive","source_fields":["age"]}}
files: [Upload customer_data.csv and transaction_history.json]
```

## Expected Output Fields
- customer_name
- age
- income_bracket
- risk_profile
- investment_goals (array)
- financial_products (array)
- credit_score (optional)
- existing_accounts (optional)
- marital_status (optional)
- dependents (optional)
- customer_segment (derived)
- risk_category (derived)

## Test Objectives
1. Verify extraction of financial customer data
2. Test income bracket classification
3. Validate risk profile assessment
4. Check derived field calculations for customer segmentation
5. Ensure investment goals are extracted as arrays
