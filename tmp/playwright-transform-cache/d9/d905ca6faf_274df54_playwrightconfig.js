// 18794455a5bf18904090a91e655ae6b1ad0cb73f
import { defineConfig } from '@playwright/test';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
export default defineConfig({
  testDir: './tests',
  workers: 1,
  use: {
    baseURL: 'http://127.0.0.1:5187',
    channel: process.env.TEST_BROWSER || 'chrome'
  },
  webServer: [{
    command: 'node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5187 --strictPort',
    env: {
      VITE_API_URL: 'http://127.0.0.1:8197/api'
    },
    url: 'http://127.0.0.1:5187'
  }, {
    command: (existsSync('../backend/.venv/Scripts/python.exe') ? '"' + resolve('../backend/.venv/Scripts/python.exe') + '"' : 'python') + ' -B ../backend/tests/browser_server.py',
    url: 'http://127.0.0.1:8197/api/health'
  }]
});
//# sourceMappingURL=data:application/json;charset=utf-8;base64,eyJ2ZXJzaW9uIjozLCJuYW1lcyI6WyJkZWZpbmVDb25maWciLCJleGlzdHNTeW5jIiwicmVzb2x2ZSIsInRlc3REaXIiLCJ3b3JrZXJzIiwidXNlIiwiYmFzZVVSTCIsImNoYW5uZWwiLCJwcm9jZXNzIiwiZW52IiwiVEVTVF9CUk9XU0VSIiwid2ViU2VydmVyIiwiY29tbWFuZCIsIlZJVEVfQVBJX1VSTCIsInVybCJdLCJzb3VyY2VzIjpbInBsYXl3cmlnaHQuY29uZmlnLmpzIl0sInNvdXJjZXNDb250ZW50IjpbImltcG9ydCB7IGRlZmluZUNvbmZpZyB9IGZyb20gJ0BwbGF5d3JpZ2h0L3Rlc3QnXG5pbXBvcnQgeyBleGlzdHNTeW5jIH0gZnJvbSAnbm9kZTpmcydcbmltcG9ydCB7IHJlc29sdmUgfSBmcm9tICdub2RlOnBhdGgnXG5cbmV4cG9ydCBkZWZhdWx0IGRlZmluZUNvbmZpZyh7XG4gIHRlc3REaXI6ICcuL3Rlc3RzJyxcbiAgd29ya2VyczogMSxcbiAgdXNlOiB7IGJhc2VVUkw6ICdodHRwOi8vMTI3LjAuMC4xOjUxODcnLCBjaGFubmVsOiBwcm9jZXNzLmVudi5URVNUX0JST1dTRVIgfHwgJ2Nocm9tZScgfSxcbiAgd2ViU2VydmVyOiBbXG4gICAgeyBjb21tYW5kOiAnbm9kZSBub2RlX21vZHVsZXMvdml0ZS9iaW4vdml0ZS5qcyAtLWhvc3QgMTI3LjAuMC4xIC0tcG9ydCA1MTg3IC0tc3RyaWN0UG9ydCcsXG4gICAgICBlbnY6IHsgVklURV9BUElfVVJMOiAnaHR0cDovLzEyNy4wLjAuMTo4MTk3L2FwaScgfSwgdXJsOiAnaHR0cDovLzEyNy4wLjAuMTo1MTg3JyB9LFxuICAgIHsgY29tbWFuZDogKGV4aXN0c1N5bmMoJy4uL2JhY2tlbmQvLnZlbnYvU2NyaXB0cy9weXRob24uZXhlJykgPyAnXCInICsgcmVzb2x2ZSgnLi4vYmFja2VuZC8udmVudi9TY3JpcHRzL3B5dGhvbi5leGUnKSArICdcIicgOiAncHl0aG9uJykgKyAnIC1CIC4uL2JhY2tlbmQvdGVzdHMvYnJvd3Nlcl9zZXJ2ZXIucHknLFxuICAgICAgdXJsOiAnaHR0cDovLzEyNy4wLjAuMTo4MTk3L2FwaS9oZWFsdGgnIH1cbiAgXVxufSlcbiJdLCJtYXBwaW5ncyI6IkFBQUEsU0FBU0EsWUFBWSxRQUFRLGtCQUFrQjtBQUMvQyxTQUFTQyxVQUFVLFFBQVEsU0FBUztBQUNwQyxTQUFTQyxPQUFPLFFBQVEsV0FBVztBQUVuQyxlQUFlRixZQUFZLENBQUM7RUFDMUJHLE9BQU8sRUFBRSxTQUFTO0VBQ2xCQyxPQUFPLEVBQUUsQ0FBQztFQUNWQyxHQUFHLEVBQUU7SUFBRUMsT0FBTyxFQUFFLHVCQUF1QjtJQUFFQyxPQUFPLEVBQUVDLE9BQU8sQ0FBQ0MsR0FBRyxDQUFDQyxZQUFZLElBQUk7RUFBUyxDQUFDO0VBQ3hGQyxTQUFTLEVBQUUsQ0FDVDtJQUFFQyxPQUFPLEVBQUUsOEVBQThFO0lBQ3ZGSCxHQUFHLEVBQUU7TUFBRUksWUFBWSxFQUFFO0lBQTRCLENBQUM7SUFBRUMsR0FBRyxFQUFFO0VBQXdCLENBQUMsRUFDcEY7SUFBRUYsT0FBTyxFQUFFLENBQUNYLFVBQVUsQ0FBQyxxQ0FBcUMsQ0FBQyxHQUFHLEdBQUcsR0FBR0MsT0FBTyxDQUFDLHFDQUFxQyxDQUFDLEdBQUcsR0FBRyxHQUFHLFFBQVEsSUFBSSx3Q0FBd0M7SUFDL0tZLEdBQUcsRUFBRTtFQUFtQyxDQUFDO0FBRS9DLENBQUMsQ0FBQyIsImlnbm9yZUxpc3QiOltdfQ==