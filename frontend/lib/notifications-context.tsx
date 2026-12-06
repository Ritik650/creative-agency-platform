"use client";

import React, { createContext, useContext, useState, useCallback, ReactNode } from "react";

interface NotificationsContextType {
  unreadCount: number;
  setUnreadCount: (count: number) => void;
  updateUnreadCount: (delta: number) => void;
  refreshUnreadCount: () => Promise<void>;
}

const NotificationsContext = createContext<NotificationsContextType | undefined>(undefined);

export function NotificationsProvider({ children }: { children: ReactNode }) {
  const [unreadCount, setUnreadCount] = useState(0);

  const updateUnreadCount = useCallback((delta: number) => {
    setUnreadCount((prev) => Math.max(0, prev + delta));
  }, []);

  const refreshUnreadCount = useCallback(async () => {
    try {
      const { getUnreadCountAction } = await import("@/actions/notifications");
      const result = await getUnreadCountAction();
      if (result.success && result.data) {
        setUnreadCount(result.data.unreadCount);
      }
    } catch (error) {
      console.error("Failed to refresh unread count:", error);
    }
  }, []);

  return (
    <NotificationsContext.Provider
      value={{
        unreadCount,
        setUnreadCount,
        updateUnreadCount,
        refreshUnreadCount,
      }}
    >
      {children}
    </NotificationsContext.Provider>
  );
}

export function useNotifications() {
  const context = useContext(NotificationsContext);
  if (context === undefined) {
    throw new Error("useNotifications must be used within a NotificationsProvider");
  }
  return context;
}