import { Ionicons } from "@expo/vector-icons";
import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { DarkTheme, DefaultTheme, NavigationContainer } from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import React from "react";
import { useTheme } from "../context/ThemeContext";
import { AssistantScreen } from "../screens/AssistantScreen";
import { CinemaScreen } from "../screens/CinemaScreen";
import { CloudScreen } from "../screens/CloudScreen";
import { DashboardScreen } from "../screens/DashboardScreen";
import { DevicesScreen } from "../screens/DevicesScreen";
import { ProfileScreen } from "../screens/ProfileScreen";
import { StoreScreen } from "../screens/StoreScreen";
import { WorkspaceScreen } from "../screens/WorkspaceScreen";

const Tab = createBottomTabNavigator();
const Stack = createNativeStackNavigator();

const MainTabs: React.FC = () => {
  const { palette } = useTheme();
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarStyle: {
          backgroundColor: palette.surface,
          borderTopColor: palette.border,
          height: 62,
          paddingBottom: 8,
          paddingTop: 6,
        },
        tabBarActiveTintColor: palette.text,
        tabBarInactiveTintColor: palette.textMuted,
        tabBarLabelStyle: { fontSize: 10, fontWeight: "500" },
        tabBarIcon: ({ color, size }) => {
          const map: Record<string, string> = {
            Home: "home-outline",
            Devices: "glasses-outline",
            Workspace: "albums-outline",
            Store: "bag-outline",
            Profile: "person-outline",
          };
          return <Ionicons name={(map[route.name] || "ellipse-outline") as any} size={size - 2} color={color} />;
        },
      })}
    >
      <Tab.Screen name="Home" component={DashboardScreen} />
      <Tab.Screen name="Devices" component={DevicesScreen} />
      <Tab.Screen name="Workspace" component={WorkspaceScreen} />
      <Tab.Screen name="Store" component={StoreScreen} />
      <Tab.Screen name="Profile" component={ProfileScreen} />
    </Tab.Navigator>
  );
};

export const AppNavigator: React.FC = () => {
  const { mode, palette } = useTheme();
  const base = mode === "dark" ? DarkTheme : DefaultTheme;
  const navTheme = {
    ...base,
    colors: {
      ...base.colors,
      background: palette.bg,
      card: palette.surface,
      text: palette.text,
      border: palette.border,
    },
  };

  return (
    <NavigationContainer theme={navTheme}>
      <Stack.Navigator
        screenOptions={{
          headerStyle: { backgroundColor: palette.surface },
          headerTintColor: palette.text,
          headerShadowVisible: false,
        }}
      >
        <Stack.Screen name="MainTabs" component={MainTabs} options={{ headerShown: false }} />
        <Stack.Screen name="Cinema" component={CinemaScreen} options={{ title: "Virtual Cinema" }} />
        <Stack.Screen name="Assistant" component={AssistantScreen} options={{ title: "AI Concierge" }} />
        <Stack.Screen name="Cloud" component={CloudScreen} options={{ title: "Cloud Vault" }} />
      </Stack.Navigator>
    </NavigationContainer>
  );
};
