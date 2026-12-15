from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("sign-up/", views.SignUpView.as_view(), name="auth-sign-up"),
    path("sign-in/", views.SignInView.as_view(), name="auth-sign-in"),
    # Access tokens last 10 minutes. The refresh token rotates: each one works once.
    path("api/token/refresh/", TokenRefreshView.as_view(), name="karaoke-token-refresh"),
    # The signed-in participant: name, staff flag, own sign-ups
    path("api/me/", views.MeView.as_view(), name="karaoke-me"),
    path(
        "api/me/participations/",
        views.MeParticipationsView.as_view(),
        name="karaoke-me-participations",
    ),
    # Participant routes
    path("api/events/", views.ParticipantEventsView.as_view(), name="karaoke-events"),
    path("api/events/<uuid:event_id>/", views.ParticipantEventView.as_view(), name="karaoke-event"),
    path(
        "api/events/<uuid:event_id>/participation/",
        views.OwnParticipationView.as_view(),
        name="karaoke-participation",
    ),
    # Playlist: going participants read it, the owner of a song changes it
    path(
        "api/events/<uuid:event_id>/playlist/",
        views.PlaylistView.as_view(),
        name="karaoke-playlist",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/budget/",
        views.PlaylistBudgetView.as_view(),
        name="karaoke-playlist-budget",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/<uuid:song_id>/",
        views.PlaylistSongView.as_view(),
        name="karaoke-playlist-song",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/<uuid:song_id>/duet-requests/",
        views.DuetRequestsView.as_view(),
        name="karaoke-duet-requests",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/duet-requests/",
        views.DuetInboxView.as_view(),
        name="karaoke-duet-inbox",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/duet-requests/<uuid:request_id>/",
        views.DuetRequestView.as_view(),
        name="karaoke-duet-request",
    ),
    # Admin routes: 404 to everyone who is not staff
    path("api/admin/events/", views.AdminEventsView.as_view(), name="karaoke-admin-events"),
    path(
        "api/admin/events/<uuid:event_id>/participations/",
        views.AdminRosterView.as_view(),
        name="karaoke-admin-roster",
    ),
    path(
        "api/admin/events/<uuid:event_id>/participations/<uuid:participant_id>/",
        views.AdminPlacementView.as_view(),
        name="karaoke-admin-placement",
    ),
    path(
        "api/admin/events/<uuid:event_id>/",
        views.AdminEventView.as_view(),
        name="karaoke-admin-event",
    ),
    path(
        "api/admin/participants/<uuid:participant_id>/bans/",
        views.AdminBanView.as_view(),
        name="karaoke-admin-bans",
    ),
    path(
        "api/admin/participants/<uuid:participant_id>/history/",
        views.AdminHistoryView.as_view(),
        name="karaoke-admin-history",
    ),
]
