# User 03 - E-Commerce Sector Test Data

## Profile
- **Domain**: E-Commerce & Retail
- **User Type**: Frequent Online Shopper
- **Test Focus**: Customer behavior analysis and personalization

## Files Included
1. `customer_profile.json` - Customer demographics and preferences
2. `purchase_history.csv` - Transaction and purchase data
3. `engagement_data.json` - Website interactions and preferences

## Request Parameters for API Testing

### Basic Request
```
user_id: ecommerce_customer_003
extraction_type: comprehensive
```

### With E-Commerce Schema
```
desired_fields: {"customer_name":"string","purchase_history":"array","product_preferences":"array","spending_behavior":"object","total_lifetime_value":"integer"}
optional_fields: {"loyalty_status":"string","referral_source":"string","social_media":"array","wishlist":"array"}
derived_fields: {"customer_value":{"description":"Customer lifetime value category","calculation":"high_value if total_lifetime_value > 1000 else regular","source_fields":["total_lifetime_value"]}}
```

## Expected Extraction
- Customer demographics
- Purchase patterns
- Product preferences
- Engagement metrics
- Customer value segmentation