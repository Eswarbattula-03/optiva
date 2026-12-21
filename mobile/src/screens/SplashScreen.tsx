import React, { useEffect, useRef } from "react";
import { Animated, StyleSheet, Text, View } from "react-native";

export const SplashScreen: React.FC = () => {
  const opacity = useRef(new Animated.Value(0)).current;
  const scale = useRef(new Animated.Value(0.94)).current;

  useEffect(() => {
    Animated.parallel([
      Animated.timing(opacity, { toValue: 1, duration: 900, useNativeDriver: true }),
      Animated.spring(scale, { toValue: 1, friction: 8, tension: 40, useNativeDriver: true }),
    ]).start();
  }, []);

  return (
    <View style={styles.root}>
      <Animated.View style={{ alignItems: "center", opacity, transform: [{ scale }] }}>
        <View style={styles.mark} />
        <Text style={styles.brand}>OPTIVA</Text>
        <Text style={styles.tagline}>EXPERIENCE BEYOND REALITY.</Text>
      </Animated.View>
    </View>
  );
};

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: "#000000",
    alignItems: "center",
    justifyContent: "center",
  },
  mark: {
    width: 52,
    height: 52,
    borderRadius: 26,
    borderWidth: 2,
    borderColor: "#ffffff",
    marginBottom: 24,
  },
  brand: {
    color: "#ffffff",
    fontSize: 28,
    fontWeight: "600",
    letterSpacing: 12,
    marginBottom: 10,
  },
  tagline: {
    color: "#a1a1aa",
    fontSize: 10,
    letterSpacing: 4,
    fontWeight: "500",
  },
});
