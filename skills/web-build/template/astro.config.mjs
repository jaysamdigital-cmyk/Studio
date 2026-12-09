import {defineConfig} from 'astro/config';
import sitemap from '@astrojs/sitemap';
import site from './src/site.json' with {type: 'json'};

export default defineConfig({
  site: site.url,          // required for canonical URLs + sitemap
  // keep noindex/utility pages out of the sitemap
  integrations: [sitemap({filter: (page) => !/\/(thanks|404)\/?$/.test(page)})],
  build: {inlineStylesheets: 'auto'},
  compressHTML: true,
});
