from django.urls import path

from adapters.inbound.api.karaoke.views import (
    account_views,
    ban_views,
    dashboard_views,
    duet_views,
    event_views,
    guest_views,
    participant_views,
    participation_views,
    password_reset_views,
    song_views,
    token_views,
    user_views,
    verification_views,
)

urlpatterns = [
    path("sign-up/", account_views.SignUpView.as_view(), name="auth-sign-up"),
    path("sign-in/", account_views.SignInView.as_view(), name="auth-sign-in"),
    # Guests sign in with their pseudo only. Their account has no usable password.
    path("sign-in/guest/", account_views.GuestSignInView.as_view(), name="auth-sign-in-guest"),
    # Password reset: open to everyone, answers the same whatever the account state
    path(
        "password-reset/",
        password_reset_views.PasswordResetRequestView.as_view(),
        name="auth-password-reset",
    ),
    path(
        "password-reset/confirm/",
        password_reset_views.PasswordResetConfirmView.as_view(),
        name="auth-password-reset-confirm",
    ),
    # Access tokens last 10 minutes. The refresh token rotates: each one works once.
    path(
        "api/token/refresh/",
        token_views.CurrentTokenRefreshView.as_view(),
        name="karaoke-token-refresh",
    ),
    # The signed-in participant: name, staff flag, own sign-ups
    path("api/me/", participant_views.MeView.as_view(), name="karaoke-me"),
    # Verification: open to a signed-in account that is not verified yet
    path(
        "api/me/verification/",
        verification_views.VerificationView.as_view(),
        name="karaoke-verification",
    ),
    path(
        "api/me/verification/confirm/",
        verification_views.VerificationConfirmView.as_view(),
        name="karaoke-verification-confirm",
    ),
    path(
        "api/me/participations/",
        participation_views.MeParticipationsView.as_view(),
        name="karaoke-me-participations",
    ),
    # Participant routes
    path("api/events/", event_views.ParticipantEventsView.as_view(), name="karaoke-events"),
    path(
        "api/events/<uuid:event_id>/",
        event_views.ParticipantEventView.as_view(),
        name="karaoke-event",
    ),
    path(
        "api/events/<uuid:event_id>/participation/",
        participation_views.OwnParticipationView.as_view(),
        name="karaoke-participation",
    ),
    # Playlist: going participants read it, the owner of a song changes it
    path(
        "api/events/<uuid:event_id>/playlist/",
        song_views.PlaylistView.as_view(),
        name="karaoke-playlist",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/budget/",
        song_views.PlaylistBudgetView.as_view(),
        name="karaoke-playlist-budget",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/<uuid:song_id>/",
        song_views.PlaylistSongView.as_view(),
        name="karaoke-playlist-song",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/<uuid:song_id>/duet-requests/",
        duet_views.DuetRequestsView.as_view(),
        name="karaoke-duet-requests",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/duet-requests/",
        duet_views.DuetInboxView.as_view(),
        name="karaoke-duet-inbox",
    ),
    path(
        "api/events/<uuid:event_id>/playlist/duet-requests/<uuid:request_id>/",
        duet_views.DuetRequestView.as_view(),
        name="karaoke-duet-request",
    ),
    # Admin routes: 404 to everyone who is not staff
    path("api/admin/events/", event_views.AdminEventsView.as_view(), name="karaoke-admin-events"),
    path(
        "api/admin/events/<uuid:event_id>/participations/",
        participation_views.AdminRosterView.as_view(),
        name="karaoke-admin-roster",
    ),
    path(
        "api/admin/events/<uuid:event_id>/participations/<uuid:participant_id>/",
        participation_views.AdminPlacementView.as_view(),
        name="karaoke-admin-placement",
    ),
    path(
        "api/admin/events/<uuid:event_id>/",
        event_views.AdminEventView.as_view(),
        name="karaoke-admin-event",
    ),
    # Admin: import the sign-up sheet (CSV export) of one evening
    path(
        "api/admin/guests/import/",
        guest_views.GuestImportView.as_view(),
        name="karaoke-admin-guests-import",
    ),
    path(
        "api/admin/dashboard/",
        dashboard_views.AdminDashboardView.as_view(),
        name="karaoke-admin-dashboard",
    ),
    # Admin routes for the reset requests: 404 to everyone who is not staff
    path(
        "api/admin/password-reset-requests/",
        password_reset_views.AdminPasswordResetRequestsView.as_view(),
        name="karaoke-admin-password-resets",
    ),
    path(
        "api/admin/password-reset-requests/<uuid:participant_id>/accept/",
        password_reset_views.AdminPasswordResetAcceptView.as_view(),
        name="karaoke-admin-password-reset-accept",
    ),
    path(
        "api/admin/password-reset-requests/<uuid:participant_id>/refuse/",
        password_reset_views.AdminPasswordResetRefuseView.as_view(),
        name="karaoke-admin-password-reset-refuse",
    ),
    path(
        "api/admin/participants/",
        user_views.AdminUsersView.as_view(),
        name="karaoke-admin-users",
    ),
    path(
        "api/admin/participants/<uuid:participant_id>/",
        user_views.AdminUserView.as_view(),
        name="karaoke-admin-user",
    ),
    path(
        "api/admin/participants/<uuid:participant_id>/bans/",
        ban_views.AdminBanView.as_view(),
        name="karaoke-admin-bans",
    ),
    path(
        "api/admin/participants/<uuid:participant_id>/verification/",
        verification_views.AdminVerificationView.as_view(),
        name="karaoke-admin-verification",
    ),
    path(
        "api/admin/participants/<uuid:participant_id>/history/",
        participant_views.AdminHistoryView.as_view(),
        name="karaoke-admin-history",
    ),
]
