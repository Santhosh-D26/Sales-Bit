import requests
import time
import json

BASE_URL = "http://sales_backend:8000"
USERNAME = "admin"
PASSWORD = "password123"

def print_result(name, success, info=""):
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status} | {name.ljust(30)} {info}")

def run_tests():
    print("Starting End-to-End Pipeline Tests for MA'AT Metrics...")
    print("-" * 60)
    
    # 1. Test Authentication
    token = None
    try:
        data = {"username": "admin", "password": "admin123"}
        response = requests.post(f"{BASE_URL}/api/v1/auth/login", data=data)
        if response.status_code == 200:
            token = response.json().get("access_token")
            print_result("Authentication", True, f"Token received")
        else:
            print_result("Authentication", False, f"Status: {response.status_code}")
            return
    except Exception as e:
        print_result("Authentication", False, str(e))
        return

    headers = {"Authorization": f"Bearer {token}"}

    # 2. Test Sales Summary
    try:
        response = requests.get(f"{BASE_URL}/api/v1/sales/summary", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print_result("Sales Summary API", True, f"Total Sales: {data.get('total_sales', 'N/A')}")
        else:
            print_result("Sales Summary API", False, f"Status: {response.status_code}")
    except Exception as e:
        print_result("Sales Summary API", False, str(e))

    # 3. Test Daily Sales
    try:
        response = requests.get(f"{BASE_URL}/api/v1/sales/daily?days=7", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print_result("Daily Sales API", True, f"Records: {len(data)}")
        else:
            print_result("Daily Sales API", False, f"Status: {response.status_code}")
    except Exception as e:
        print_result("Daily Sales API", False, str(e))

    # 4. Test Sales By Category
    try:
        response = requests.get(f"{BASE_URL}/api/v1/sales/by-category?days=30", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print_result("Category Sales API", True, f"Categories: {len(data)}")
        else:
            print_result("Category Sales API", False, f"Status: {response.status_code}")
    except Exception as e:
        print_result("Category Sales API", False, str(e))

    # 5. Test Heatmap Data
    try:
        response = requests.get(f"{BASE_URL}/api/v1/reports/monthly-heatmap?year=2024&month=1", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print_result("Heatmap API", True, f"Days: {len(data)}")
        else:
            print_result("Heatmap API", False, f"Status: {response.status_code}")
    except Exception as e:
        print_result("Heatmap API", False, str(e))

    # 6. Test Model Performances
    try:
        response = requests.get(f"{BASE_URL}/api/v1/models/comparison", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print_result("Model Performances API", True, f"Models: {len(data)}")
        else:
            print_result("Model Performances API", False, f"Status: {response.status_code}")
    except Exception as e:
        print_result("Model Performances API", False, str(e))

    # 7. Test Forecast Comparison
    try:
        response = requests.get(f"{BASE_URL}/api/v1/forecasts/compare?model_name=arima&days=7", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print_result("Forecast Compare API", True, f"Records: {len(data)}")
        else:
            print_result("Forecast Compare API", False, f"Status: {response.status_code}")
    except Exception as e:
        print_result("Forecast Compare API", False, str(e))

    # 8. Test Forecast Trigger (Prophet)
    try:
        response = requests.post(f"{BASE_URL}/api/v1/forecasts/trigger", json={"model_name": "prophet", "horizon_days": 7}, headers=headers)
        if response.status_code == 200:
            data = response.json()
            print_result("Forecast Trigger (Prophet)", True, f"Message: {data.get('message', 'Success')}")
        else:
            print_result("Forecast Trigger (Prophet)", False, f"Status: {response.status_code} - {response.text}")
    except Exception as e:
        print_result("Forecast Trigger (Prophet)", False, str(e))

    print("-" * 60)
    print("End-to-End Pipeline Tests Completed.")

if __name__ == "__main__":
    run_tests()
