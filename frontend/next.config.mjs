/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Type + lint errors still surface in `npm run lint` / editor; we don't want a
  // stray lint rule to block production builds in CI for this foundation.
  eslint: { ignoreDuringBuilds: true },
};

export default nextConfig;
