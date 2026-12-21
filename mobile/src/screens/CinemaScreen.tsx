import React, { useEffect, useState } from "react";
import {
  ScrollView,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
} from "react-native";

import { VideoView, useVideoPlayer } from "expo-video";
import { apiRequest, resolveMediaUrl } from "../config/api";
import { useTheme } from "../context/ThemeContext";
import { FilmItem } from "../types/models";

export const CinemaScreen: React.FC = () => {
  const { palette } = useTheme();

  const [films, setFilms] = useState<FilmItem[]>([]);
  const [active, setActive] = useState<FilmItem | null>(null);
  const [muted, setMuted] = useState(false);

  const player = useVideoPlayer(null, (player) => {
    player.loop = true;
  });

  useEffect(() => {
    const loadFilms = async () => {
      try {
        const res = await apiRequest<{ films: FilmItem[] }>(
          "/api/mobile/cinema/"
        );

        setFilms(res.films || []);

        if (res.films?.length) {
          setActive(res.films[0]);
        }
      } catch (error) {
        console.log("Cinema loading error:", error);
      }
    };

    loadFilms();
  }, []);

  useEffect(() => {
    if (active?.video_url) {
      player.replace(resolveMediaUrl(active.video_url));
      player.play();
    }
  }, [active?.video_url, player]);

  useEffect(() => {
    player.muted = muted;
  }, [muted, player]);

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: "#000000" }}
      contentContainerStyle={styles.content}
    >
      <Text style={styles.eyebrow}>OPTIVA EXPERIENCE</Text>

      <Text style={styles.heading}>Screening Room</Text>

      <View style={styles.playerWrap}>
        {active?.video_url ? (
          <VideoView
            player={player}
            style={styles.video}
            nativeControls
            contentFit="contain"
          />
        ) : (
          <View style={styles.placeholder}>
            <Text style={styles.placeholderText}>
              Connecting to OPTIVA Cinema stream...
            </Text>
          </View>
        )}
      </View>

      {active && (
        <View style={styles.metaRow}>
          <View style={{ flex: 1 }}>
            <Text style={styles.title}>{active.title}</Text>

            <Text style={styles.subtitle}>{active.subtitle}</Text>
          </View>

          <TouchableOpacity
            onPress={() => setMuted(!muted)}
            style={styles.muteBtn}
          >
            <Text style={styles.buttonText}>
              {muted ? "Unmute" : "Mute"}
            </Text>
          </TouchableOpacity>
        </View>
      )}

      <Text style={styles.section}>LIBRARY</Text>

      {films.map((film) => (
        <TouchableOpacity
          key={film.id}
          onPress={() => setActive(film)}
          style={[
            styles.filmRow,
            {
              borderColor:
                active?.id === film.id
                  ? "#ffffff"
                  : "rgba(255,255,255,0.12)",
            },
          ]}
        >
          <Text style={styles.title}>{film.title}</Text>

          <Text style={styles.subtitle}>{film.subtitle}</Text>
        </TouchableOpacity>
      ))}
    </ScrollView>
  );
};

const styles = StyleSheet.create({
  content: {
    padding: 20,
    gap: 12,
    paddingBottom: 40,
  },

  eyebrow: {
    color: "#a1a1aa",
    fontSize: 10,
    letterSpacing: 2.5,
  },

  heading: {
    color: "#ffffff",
    fontSize: 26,
    fontWeight: "600",
    marginBottom: 4,
  },

  playerWrap: {
    borderRadius: 20,
    overflow: "hidden",
    backgroundColor: "#09090b",
    aspectRatio: 16 / 9,
  },

  video: {
    width: "100%",
    height: "100%",
  },

  placeholder: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
  },

  placeholderText: {
    color: "#71717a",
    fontSize: 13,
  },

  metaRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingVertical: 8,
  },

  title: {
    color: "#ffffff",
    fontSize: 16,
    fontWeight: "600",
  },

  subtitle: {
    color: "#a1a1aa",
    fontSize: 12,
    marginTop: 2,
  },

  muteBtn: {
    borderWidth: 1,
    borderColor: "rgba(255,255,255,0.28)",
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 7,
  },

  buttonText: {
    color: "#ffffff",
    fontSize: 12,
  },

  section: {
    color: "#a1a1aa",
    fontSize: 12,
    letterSpacing: 2,
    marginTop: 12,
  },

  filmRow: {
    borderWidth: 1,
    borderRadius: 14,
    padding: 14,
    gap: 4,
  },
});