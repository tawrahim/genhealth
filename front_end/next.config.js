/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Generate a static export so we can deploy to Firebase Hosting easily
  output: 'export',
  images: { unoptimized: true },
  // Ensure paths like /login resolve to /login/index.html in the export
  trailingSlash: true,
};

module.exports = nextConfig;
