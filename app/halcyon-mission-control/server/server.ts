import { createApp, analytics, files, genie, lakebase, server } from '@databricks/appkit';
import { setupActionRoutes } from './routes/actions';

createApp({
  plugins: [analytics(), files(), genie({ timeout: 0 }), lakebase(), server()],
  async onPluginsReady(appkit) {
    await setupActionRoutes(appkit);
  },
}).catch(console.error);
