"use server";

/**
 * Server actions for notifications.
 * Handles fetching notification data from the backend API.
 */

import { getAuthToken } from "@/lib/auth-cookies";

/**
 * Base URL for the backend API.
 */
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * Unread count response from the API.
 */
export interface UnreadCountResponse {
  unreadCount: number;
  byType: Record<string, number>;
}

/**
 * Notification interface matching backend response.
 */
export interface Notification {
  id: string;
  userId: string;
  type: string;
  title: string;
  message: string;
  severity: string;
  read: boolean;
  createdAt: string;
  link: string | null;
}

/**
 * Result of the get unread count action.
 */
export interface GetUnreadCountResult {
  success: boolean;
  error?: string;
  data?: UnreadCountResponse;
}

/**
 * Result of the get notifications action.
 */
export interface GetNotificationsResult {
  success: boolean;
  error?: string;
  notifications?: Notification[];
}

/**
 * Result of the mark read action.
 */
export interface MarkReadResult {
  success: boolean;
  error?: string;
  data?: {
    id: string;
    read: boolean;
    message: string;
  };
}

/**
 * Result of the mark all read action.
 */
export interface MarkAllReadResult {
  success: boolean;
  error?: string;
  data?: {
    count: number;
    message: string };
}

/**
 * Result of the delete notification action.
 */
export interface DeleteNotificationResult {
  success: boolean;
  error?: string;
  data?: {
    id: string;
    message: string;
  };
}

/**
 * Server action to get the unread notifications count.
 * Uses the auth token from cookies to authenticate.
 *
 * @returns GetUnreadCountResult with unread count data
 */
export async function getUnreadCountAction(): Promise<GetUnreadCountResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/notifications/unread-count`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch unread count";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // Ignore JSON parsing errors
      }

      return {
        success: false,
        error: errorMessage,
      };
    }

    const data = await response.json();

    return {
      success: true,
      data: {
        unreadCount: data.unreadCount,
        byType: data.byType,
      },
    };
  } catch (error) {
    console.error("Get unread count error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Server action to get all notifications for the current user.
 * Uses the auth token from cookies to authenticate.
 *
 * @returns GetNotificationsResult with notifications list
 */
export async function getNotificationsAction(): Promise<GetNotificationsResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(`${API_BASE_URL}/api/notifications/`, {
      method: "GET",
      headers: {
        "Content-Type": "application/json",
        Cookie: `access_token=${token}`,
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let errorMessage = "Failed to fetch notifications";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // Ignore JSON parsing errors
      }

      return {
        success: false,
        error: errorMessage,
      };
    }

    const data = await response.json();

    return {
      success: true,
      notifications: data.notifications,
    };
  } catch (error) {
    console.error("Get notifications error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Server action to mark a notification as read or unread.
 * Uses the auth token from cookies to authenticate.
 *
 * @param notificationId - The ID of the notification to update
 * @param read - The new read status
 * @returns MarkReadResult with updated notification status
 */
export async function markNotificationReadAction(
  notificationId: string,
  read: boolean
): Promise<MarkReadResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/notifications/${notificationId}/read`,
      {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        body: JSON.stringify({ read }),
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to update notification";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // Ignore JSON parsing errors
      }

      return {
        success: false,
        error: errorMessage,
      };
    }

    const data = await response.json();

    return {
      success: true,
      data: {
        id: data.id,
        read: data.read,
        message: data.message,
      },
    };
  } catch (error) {
    console.error("Mark notification read error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Server action to mark all notifications as read.
 * Uses the auth token from cookies to authenticate.
 *
 * @returns MarkAllReadResult with count of updated notifications
 */
export async function markAllNotificationsReadAction(): Promise<MarkAllReadResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/notifications/mark-all-read`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to mark all as read";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // Ignore JSON parsing errors
      }

      return {
        success: false,
        error: errorMessage,
      };
    }

    const data = await response.json();

    return {
      success: true,
      data: {
        count: data.count,
        message: data.message,
      },
    };
  } catch (error) {
    console.error("Mark all notifications read error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}

/**
 * Server action to delete a notification.
 * Uses the auth token from cookies to authenticate.
 *
 * @param notificationId - The ID of the notification to delete
 * @returns DeleteNotificationResult with deletion confirmation
 */
export async function deleteNotificationAction(
  notificationId: string
): Promise<DeleteNotificationResult> {
  const token = await getAuthToken();

  if (!token) {
    return {
      success: false,
      error: "Not authenticated",
    };
  }

  try {
    const response = await fetch(
      `${API_BASE_URL}/api/notifications/${notificationId}`,
      {
        method: "DELETE",
        headers: {
          "Content-Type": "application/json",
          Cookie: `access_token=${token}`,
        },
        cache: "no-store",
      }
    );

    if (!response.ok) {
      let errorMessage = "Failed to delete notification";
      try {
        const errorData = await response.json();
        errorMessage = errorData.detail || errorMessage;
      } catch {
        // Ignore JSON parsing errors
      }

      return {
        success: false,
        error: errorMessage,
      };
    }

    const data = await response.json();

    return {
      success: true,
      data: {
        id: data.id,
        message: data.message,
      },
    };
  } catch (error) {
    console.error("Delete notification error:", error);
    return {
      success: false,
      error: "An unexpected error occurred. Please try again.",
    };
  }
}
