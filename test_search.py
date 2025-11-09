import requests
from bs4 import BeautifulSoup

# Start a session
session = requests.Session()

# Login
login_url = 'http://127.0.0.1:8000/'
login_data = {
    'username': 'admin',
    'password': 'admin'
}
response = session.post(login_url, data=login_data)

if response.url == 'http://127.0.0.1:8000/dashboard/':
    print("Login successful")

    # Test search
    search_url = 'http://127.0.0.1:8000/dashboard/?search=test'
    search_response = session.get(search_url)

    soup = BeautifulSoup(search_response.text, 'html.parser')

    # Check if search query is in the page
    search_input = soup.find('input', {'name': 'search'})
    if search_input and search_input.get('value') == 'test':
        print("Search query 'test' is present in the form")

    # Check if tables have data (assuming dummy data is there)
    tables = soup.find_all('table')
    if tables:
        print("Tables are present on the dashboard")
        for i, table in enumerate(tables):
            rows = table.find_all('tr')
            print(f"Table {i+1} has {len(rows)} rows")
    else:
        print("No tables found")

else:
    print("Login failed")
    print(response.text)
