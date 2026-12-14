// front/src/app/contexts/layout-context.tsx

import { createContext, useContext, useState, ReactNode } from "react";

interface LayoutContextType {
     bodyClassName: string;
     setBodyClassName: (className: string) => void;
}

const LayoutContext = createContext<LayoutContextType | null>(null);

export function LayoutProvider({ children }: { children: ReactNode }) {
     const [bodyClassName, setBodyClassName] = useState("");

     return (
          <LayoutContext.Provider value={{ bodyClassName, setBodyClassName }}>
               {children}
          </LayoutContext.Provider>
     );
}

export function useLayout() {
     const ctx = useContext(LayoutContext);
     if (!ctx) throw new Error("useLayout must be used within LayoutProvider");
     return ctx;
}