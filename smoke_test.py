"""
smoke_test.py - End-to-end route verification for FoodRescue.
Run from project root: python smoke_test.py
"""
import os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, '.')

from app import create_app

app = create_app({
    'WTF_CSRF_ENABLED': False,
    'TESTING': True,
    'SECRET_KEY': 'smoke-test-secret',
})
client = app.test_client()

errors = []
passed = []

def check(label, resp, expect=200):
    if resp.status_code != expect:
        errors.append(f'FAIL  [{resp.status_code}] {label}')
    else:
        passed.append(f'OK    [{resp.status_code}] {label}')

with app.test_request_context():
    pass

with client:
    # --- Public pages ---
    check('Landing page', client.get('/'))
    check('Login page', client.get('/auth/login'))
    check('Register page', client.get('/auth/register'))

    # --- Admin ---
    check('Admin login', client.post('/auth/login',
          data={'email': 'admin@foodrescue.org', 'password': 'Admin@123'},
          follow_redirects=True))
    check('Admin dashboard', client.get('/admin/dashboard'))
    check('Admin users', client.get('/admin/users'))
    check('Admin users filter', client.get('/admin/users?role=ngo'))
    check('Admin donations', client.get('/admin/donations'))
    check('Admin donations filter', client.get('/admin/donations?status=available'))
    check('Admin issues', client.get('/admin/issues'))
    check('Admin analytics', client.get('/admin/analytics'))
    client.get('/auth/logout', follow_redirects=True)

    # --- Donor ---
    check('Donor login', client.post('/auth/login',
          data={'email': 'donor@greenbistro.com', 'password': 'Donor@123'},
          follow_redirects=True))
    check('Donor dashboard', client.get('/donor/dashboard'))
    check('Donor add page', client.get('/donor/add'))
    check('Donor view donation 1', client.get('/donor/donation/1'))
    check('Donor view donation 2', client.get('/donor/donation/2'))
    # Donor cannot access NGO/admin
    check('Donor blocked from NGO browse', client.get('/ngo/browse'), expect=403)
    check('Donor blocked from admin',      client.get('/admin/dashboard'), expect=403)
    client.get('/auth/logout', follow_redirects=True)

    # --- NGO ---
    check('NGO login', client.post('/auth/login',
          data={'email': 'contact@hopefoundation.org', 'password': 'NGO@1234'},
          follow_redirects=True))
    check('NGO dashboard', client.get('/ngo/dashboard'))
    check('NGO browse', client.get('/ngo/browse'))
    check('NGO browse q filter', client.get('/ngo/browse?q=Biryani'))
    check('NGO browse city filter', client.get('/ngo/browse?city=Mumbai'))
    check('NGO browse category filter', client.get('/ngo/browse?category=Cooked'))
    check('NGO browse urgent filter', client.get('/ngo/browse?urgent=1'))
    check('NGO request page', client.get('/ngo/request/2'))
    # NGO cannot access donor/admin
    check('NGO blocked from donor dashboard', client.get('/donor/dashboard'), expect=403)
    check('NGO blocked from admin', client.get('/admin/dashboard'), expect=403)
    client.get('/auth/logout', follow_redirects=True)

    # --- Unauthenticated guards ---
    check('Unauth donor redirect',  client.get('/donor/dashboard'), expect=302)
    check('Unauth ngo redirect',    client.get('/ngo/dashboard'),   expect=302)
    check('Unauth admin redirect',  client.get('/admin/dashboard'), expect=302)

print()
for p in passed:
    print(p)
print()
if errors:
    print('=' * 50)
    print(f'  {len(errors)} FAILED / {len(passed)} passed')
    for e in errors:
        print(' ', e)
    sys.exit(1)
else:
    print('=' * 50)
    print(f'  All {len(passed)} routes OK - no errors')
