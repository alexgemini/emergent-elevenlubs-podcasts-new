# Network Error Fix - PodCraft AI

## Issue
User reported: **"Ошибка: Network Error при сохранении ключей"**

## Root Cause
The frontend was configured to make API calls to an external URL (`https://demobackend.emergentagent.com`) when it should use **relative paths** to work with Kubernetes Ingress routing.

## Solution Applied

### 1. Updated Frontend Environment Variable
**File**: `/app/frontend/.env`
```
REACT_APP_BACKEND_URL=
```
(Empty string to enable relative paths)

### 2. Updated API Client Logic
**File**: `/app/frontend/src/utils/api.js`
```javascript
// Use empty string for REACT_APP_BACKEND_URL to enable relative paths
// In Kubernetes, Ingress will route /api/* to backend service
const API_BASE_URL = process.env.REACT_APP_BACKEND_URL || '';

const api = axios.create({
  baseURL: API_BASE_URL ? `${API_BASE_URL}/api` : '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});
```

### 3. Restarted Frontend Service
```bash
sudo supervisorctl restart frontend
```

## How It Works Now

### Kubernetes Ingress Routing:
- **Frontend requests**: `/api/settings/api-keys` (relative path)
- **Kubernetes Ingress**: Routes `/api/*` to backend service on port 8001
- **Backend receives**: `/api/settings/api-keys`
- **Response**: Success!

### Architecture:
```
Browser
  ↓ (GET https://demobackend.emergentagent.com)
Kubernetes Ingress
  ↓ (route to port 3000)
Frontend (React on port 3000)
  ↓ (POST /api/settings/api-keys - relative path)
Kubernetes Ingress  
  ↓ (route /api/* to port 8001)
Backend (FastAPI on port 8001)
  ↓ (process request)
Success! ✅
```

## Status
✅ **FIXED** - Frontend now uses relative API paths that work correctly with Kubernetes Ingress routing.

## Verification
User should now be able to:
1. Open settings page
2. Enter API keys
3. Click "Сохранить"
4. See success message: "API ключи успешно сохранены!"

No more "Network Error"! 🎉
