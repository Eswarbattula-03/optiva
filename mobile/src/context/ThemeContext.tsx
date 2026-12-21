import React, { createContext, useContext, useState } from "react";
import { ThemeMode } from "../types/models";

export interface Palette {
  mode: ThemeMode;
  bg: string;
  surface: string;
  card: string;
  border: string;
  text: string;
  textSecondary: string;
  textMuted: string;
  buttonBg: string;
  buttonText: string;
  pillBg: string;
  accent: string;
  success: string;
  warning: string;
  danger: string;
}

const DARK: Palette = {
  mode: "dark",
  bg: "#000000",
  surface: "#0b0b0e",
  card: "#121216",
  border: "rgba(255,255,255,0.12)",
  text: "#f5f5f7",
  textSecondary: "#a1a1aa",
  textMuted: "#71717a",
  buttonBg: "#ffffff",
  buttonText: "#000000",
  pillBg: "rgba(255,255,255,0.08)",
  accent: "#2997ff",
  success: "#30d158",
  warning: "#ffd60a",
  danger: "#ff453a",
};

const LIGHT: Palette = {
  mode: "light",
  bg: "#f5f5f7",
  surface: "#ffffff",
  card: "#ffffff",
  border: "rgba(0,0,0,0.08)",
  text: "#1d1d1f",
  textSecondary: "#515154",
  textMuted: "#86868b",
  buttonBg: "#1d1d1f",
  buttonText: "#ffffff",
  pillBg: "rgba(0,0,0,0.05)",
  accent: "#0066cc",
  success: "#248a3d",
  warning: "#b25000",
  danger: "#d70015",
};

interface ThemeContextValue {
  mode: ThemeMode;
  palette: Palette;
  setMode: (mode: ThemeMode) => void;
  toggleMode: () => void;
}

const ThemeContext = createContext<ThemeContextValue>({
  mode: "dark",
  palette: DARK,
  setMode: () => {},
  toggleMode: () => {},
});

export const ThemeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mode, setMode] = useState<ThemeMode>("dark");
  const palette = mode === "dark" ? DARK : LIGHT;
  const toggleMode = () => setMode((prev) => (prev === "dark" ? "light" : "dark"));

  return (
    <ThemeContext.Provider value={{ mode, palette, setMode, toggleMode }}>
      {children}
    </ThemeContext.Provider>
  );
};

export const useTheme = () => useContext(ThemeContext);
