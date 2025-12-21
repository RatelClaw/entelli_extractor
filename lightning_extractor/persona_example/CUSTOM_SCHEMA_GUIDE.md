# 📋 Custom Schema Guide for Lightning Extractor

## 🎯 **Overview**

The Lightning Extractor now supports **fully customizable output schemas**, allowing you to define exactly what persona fields you want to extract from your data.

## ✨ **Key Features**

1. **Desired Fields** - Required fields that must be extracted
2. **Optional Fields** - Fields to extract if available
3. **Derived Fields** - Calculated fields based on other extracted data
4. **Field Types** - Support for string, integer, array, object, boolean
5. **Industry Templates** - Pre-built schemas for banking, healthcare, e-commerce

---

## 🚀 **Quick Start**

### API Usage with Custom Schema

```bash
curl -X 'POST' \
  'http://localhost:8001/extract-lightning' \
  -H 'Content-Type: multipart/form-data' \
  -F 'files=@customer_data.csv' \
  -F 'user_id=user_001' \
  -F 'extraction_type=comprehensive' \
  -F 'desired_fields={"customer_name":"string","age":"integer","income_bracket":"string"}' \
  -F 'optional_fields={"email":"string","phone":"string"}' \
  -F 'derived_fields={"age_category":{"description":"Age group","calculation":"young if age < 30 else adult","source_fields":["age"]}}'
```

### CLI Usage with Custom Schema

```bash
# Create a schema file
cat > my_schema.json << EOF
{
  "desired_fields": {
    "name": "string",
    "age": "integer",
    "occupation": "string"
  },
  "optional_fields": {
    "email": "string"
  }
}
EOF

# Run extraction with custom schema
python lightning_persona_extractor.py \
  --files customer_data.csv \
  --user-id user_001 \
  --type comprehensive \
  --schema my_schema.json
```

---

## 📚 **Schema Structure**

### Basic Schema Format

```json
{
  "desired_fields": {
    "field_name": "field_type",
    "another_field": "field_type"
  },
  "optional_fields": {
    "optional_field": "field_type"
  },
  "derived_fields": {
    "calculated_field": {
      "description": "Human readable description",
      "calculation": "Calculation logic",
      "source_fields": ["source1", "source2"]
    }
  }
}
```

### Supported Field Types

| Type | Description | Example |
|------|-------------|---------|
| `string` | Text data | "John Doe", "San Francisco" |
| `integer` | Whole numbers | 25, 100000 |
| `array` | List of items | ["tech", "sports", "travel"] |
| `object` | Nested structure | {"city": "NYC", "state": "NY"} |
| `boolean` | True/false | true, false |

---

## 🏦 **Industry-Specific Examples**

### Banking Schema

```json
{
  "desired_fields": {
    "customer_name": "string",
    "age": "integer",
    "income_bracket": "string",
    "risk_profile": "string",
    "investment_goals": "array",
    "financial_products": "array"
  },
  "optional_fields": {
    "credit_score": "integer",
    "existing_accounts": "array",
    "preferred_contact_method": "string",
    "marital_status": "string",
    "dependents": "integer"
  },
  "derived_fields": {
    "customer_segment": {
      "description": "Customer segment classification",
      "calculation": "'premium' if income_bracket == 'high' and age > 35 else 'standard'",
      "source_fields": ["income_bracket", "age"]
    },
    "risk_category": {
      "description": "Investment risk category",
      "calculation": "'conservative' if age > 50 else 'moderate' if age > 30 else 'aggressive'",
      "source_fields": ["age"]
    }
  }
}
```

### Healthcare Schema

```json
{
  "desired_fields": {
    "patient_id": "string",
    "age": "integer",
    "medical_conditions": "array",
    "medications": "array",
    "lifestyle_factors": "object"
  },
  "optional_fields": {
    "insurance_provider": "string",
    "emergency_contact": "string",
    "preferred_language": "string",
    "allergies": "array"
  },
  "derived_fields": {
    "risk_level": {
      "description": "Health risk assessment",
      "calculation": "'high' if len(medical_conditions) > 3 else 'low'",
      "source_fields": ["medical_conditions"]
    },
    "age_group": {
      "description": "Patient age category",
      "calculation": "'pediatric' if age < 18 else 'adult' if age < 65 else 'senior'",
      "source_fields": ["age"]
    }
  }
}
```

### E-Commerce Schema

```json
{
  "desired_fields": {
    "customer_name": "string",
    "purchase_history": "array",
    "product_preferences": "array",
    "spending_behavior": "object",
    "total_lifetime_value": "integer"
  },
  "optional_fields": {
    "loyalty_status": "string",
    "referral_source": "string",
    "social_media": "array",
    "wishlist": "array"
  },
  "derived_fields": {
    "customer_value": {
      "description": "Customer lifetime value category",
      "calculation": "'high_value' if total_lifetime_value > 1000 else 'regular'",
      "source_fields": ["total_lifetime_value"]
    },
    "engagement_level": {
      "description": "Customer engagement classification",
      "calculation": "'active' if len(purchase_history) > 5 else 'inactive'",
      "source_fields": ["purchase_history"]
    }
  }
}
```

---

## 🔧 **Advanced Features**

### Derived Field Calculations

Derived fields allow you to calculate new values based on extracted data:

```json
{
  "derived_fields": {
    "age_category": {
      "description": "Age category for segmentation",
      "calculation": "'young_adult' if age < 30 else 'adult' if age < 50 else 'senior'",
      "source_fields": ["age"]
    },
    "income_level": {
      "description": "Income classification",
      "calculation": "'high' if income > 100000 else 'medium' if income > 50000 else 'low'",
      "source_fields": ["income"]
    },
    "customer_tier": {
      "description": "Customer tier based on multiple factors",
      "calculation": "'platinum' if income_level == 'high' and age > 40 else 'gold' if income_level == 'medium' else 'silver'",
      "source_fields": ["income_level", "age"]
    }
  }
}
```

### Nested Object Fields

Extract complex nested structures:

```json
{
  "desired_fields": {
    "contact_info": "object",
    "address": "object",
    "preferences": "object"
  }
}
```

This will extract:
```json
{
  "contact_info": {
    "email": "user@example.com",
    "phone": "+1234567890"
  },
  "address": {
    "street": "123 Main St",
    "city": "San Francisco",
    "state": "CA"
  }
}
```

---

## 📊 **API Endpoints**

### Get Schema Examples
```bash
GET /schema-examples
```

Returns pre-built schema examples for different industries.

### Extract with Custom Schema
```bash
POST /extract-lightning
```

Parameters:
- `files`: Multiple files to process
- `user_id`: User identifier
- `extraction_type`: basic, detailed, or comprehensive
- `desired_fields`: JSON string of required fields
- `optional_fields`: JSON string of optional fields
- `derived_fields`: JSON string of derived field configurations

---

## 💡 **Best Practices**

### 1. Start Simple
Begin with a basic schema and add complexity as needed:

```json
{
  "desired_fields": {
    "name": "string",
    "age": "integer",
    "occupation": "string"
  }
}
```

### 2. Use Descriptive Field Names
Make field names clear and self-documenting:

```json
{
  "desired_fields": {
    "customer_lifetime_value": "integer",
    "preferred_contact_method": "string",
    "product_category_preferences": "array"
  }
}
```

### 3. Leverage Derived Fields
Calculate insights automatically:

```json
{
  "derived_fields": {
    "customer_segment": {
      "description": "Automated customer segmentation",
      "calculation": "segment_logic",
      "source_fields": ["age", "income", "purchase_history"]
    }
  }
}
```

### 4. Balance Required vs Optional
Only mark fields as required if they're critical:

```json
{
  "desired_fields": {
    "customer_id": "string",
    "name": "string"
  },
  "optional_fields": {
    "email": "string",
    "phone": "string",
    "social_media": "array"
  }
}
```

---

## 🎯 **Use Cases**

### Customer Segmentation
Extract and classify customers automatically:
- Demographics + behaviors → segment classification
- Purchase history → customer value tier
- Engagement metrics → retention risk

### Risk Assessment
Calculate risk profiles from multiple data sources:
- Financial data → credit risk
- Health data → medical risk
- Behavioral data → fraud risk

### Personalization
Extract preferences for targeted experiences:
- Product preferences → recommendations
- Communication preferences → channel optimization
- Behavioral patterns → timing optimization

---

## 🔍 **Testing Your Schema**

### 1. Test with Sample Data
```bash
# Create test data
echo '{"name":"John","age":35,"income":75000}' > test.json

# Test extraction
python lightning_persona_extractor.py \
  --files test.json \
  --schema your_schema.json \
  --type comprehensive
```

### 2. Validate Output
Check that all desired fields are present and derived fields are calculated correctly.

### 3. Iterate and Refine
Adjust your schema based on actual extraction results.

---

## 📞 **Support**

For schema examples and templates:
```bash
curl http://localhost:8001/schema-examples
```

For API documentation:
```bash
# Visit: http://localhost:8001/docs
```

---

**Now you have full control over what persona data gets extracted!** 🎯