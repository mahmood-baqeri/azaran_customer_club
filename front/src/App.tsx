// front/src/App.tsx

import AppRouter from "./app/router";
import RouteLoader from "./shared/components/route-loader";
import { useDisableZoom } from "./shared/hooks/useDisableZoom";

export default function App() {
  useDisableZoom();
  return (
    <>
      <AppRouter />
      <RouteLoader />
    </>
  );
}