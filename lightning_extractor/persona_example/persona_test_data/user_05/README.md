# User 05 - Travel & Hospitality Sector Test Data

## Profile
- **Domain**: Travel & Hospitality
- **User Type**: Frequent Business Traveler
- **Test Focus**: Travel preference analysis and personalized recommendations

## Files Included
1. `traveler_profile.json` - Traveler demographics and preferences
2. `booking_history.csv` - Past bookings and travel patterns
3. `loyalty_data.json` - Loyalty program status and preferences

## Request Parameters for API Testing

### Basic Request
```
user_id: travel_customer_005
extraction_type: comprehensive
```

### With Travel Schema
```
desired_fields: {"traveler_name":"string","age":"integer","travel_frequency":"string","preferred_destinations":"array","booking_preferences":"object"}
optional_fields: {"loyalty_status":"string","budget_range":"string","travel_companions":"array"}
derived_fields: {"traveler_segment":{"description":"Traveler type classification","calculation":"business if travel_frequency == frequent else leisure","source_fields":["travel_frequency"]}}
```

## Expected Extraction
- Traveler demographics
- Travel patterns and frequency
- Destination preferences
- Booking behavior
- Loyalty program engagement