export default {server:{proxy:{"/api":process.env.API_URL||"http://localhost:8000"}},esbuild:{jsx:"automatic"}}
