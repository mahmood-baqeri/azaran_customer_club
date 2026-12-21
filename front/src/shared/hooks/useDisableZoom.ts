
import { useEffect } from "react";

export const useDisableZoom = (): void => {
  useEffect(() => {
    // Prevent browser zoom using Ctrl + / Ctrl -
    const handleKeyDown = (event: KeyboardEvent) => {
      if (
        (event.ctrlKey || event.metaKey) &&
        ["+", "-", "=", "0"].includes(event.key)
      ) {
        event.preventDefault();
      }
    };

    // Prevent zoom using mouse wheel + Ctrl
    const handleWheel = (event: WheelEvent) => {
      if (event.ctrlKey || event.metaKey) {
        event.preventDefault();
      }
    };

    // Prevent pinch zoom on touch devices
    const handleGesture = (event: Event) => {
      event.preventDefault();
    };

    // Prevent double-tap zoom
    let lastTouchEnd = 0;

    const handleTouchEnd = (event: TouchEvent) => {
      const now = Date.now();

      if (now - lastTouchEnd <= 300) {
        event.preventDefault();
      }

      lastTouchEnd = now;
    };

    document.addEventListener("keydown", handleKeyDown);
    document.addEventListener("wheel", handleWheel, {
      passive: false,
    });

    document.addEventListener("gesturestart", handleGesture);
    document.addEventListener("gesturechange", handleGesture);
    document.addEventListener("gestureend", handleGesture);

    document.addEventListener("touchend", handleTouchEnd, {
      passive: false,
    });

    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.removeEventListener("wheel", handleWheel);
      document.removeEventListener("gesturestart", handleGesture);
      document.removeEventListener("gesturechange", handleGesture);
      document.removeEventListener("gestureend", handleGesture);
      document.removeEventListener("touchend", handleTouchEnd);
    };
  }, []);
};
