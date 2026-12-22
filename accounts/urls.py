from django.urls import path
from . import views, profile_views as pv, discover_views as dv, social_views as sv, chat_views as cv, panel_views as pn, safety_views as sf

urlpatterns = [
    path("", views.landing, name="landing"),
    path("register/", views.register, name="register"),
    path("register/confirmed/", views.confirmed, name="confirmed"),
    path("register/password/", views.set_password, name="set_password"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("home/", views.home, name="home"),
    # profile setup wizard
    path("profile/setup/", pv.setup_basics, name="profile_setup"),
    path("profile/setup/about/", pv.setup_about, name="profile_setup_about"),
    path("profile/setup/photos/", pv.setup_photos, name="profile_setup_photos"),
    # profile
    path("profile/", pv.profile_view, name="profile"),
    path("profile/edit/", pv.profile_edit, name="profile_edit"),
    path("profile/photos/", pv.profile_photos, name="profile_photos"),
    path("profile/photos/upload/", pv.photo_upload, name="photo_upload"),
    path("profile/photos/<int:pk>/primary/", pv.photo_primary, name="photo_primary"),
    path("profile/photos/<int:pk>/delete/", pv.photo_delete, name="photo_delete"),
    # discover & people
    path("discover/", dv.discover, name="discover"),
    path("u/<int:user_id>/", dv.user_profile, name="user_profile"),
    path("visitors/", dv.visitors, name="visitors"),
    path("notifications/", dv.notifications, name="notifications"),
    path("notifications/clear/", dv.notifications_clear, name="notifications_clear"),
    # likes & matches
    path("react/<int:user_id>/", sv.react, name="react"),
    path("likes/", sv.likes, name="likes"),
    path("matches/", sv.matches, name="matches"),
    path("unmatch/<int:user_id>/", sv.unmatch, name="unmatch"),
    # chat
    path("messages/", cv.inbox, name="inbox"),
    path("chat/<int:user_id>/", cv.chat_view, name="chat"),
    path("chat/<int:user_id>/history/", cv.chat_history, name="chat_history"),
    path("chat/<int:user_id>/send/", cv.chat_send, name="chat_send"),
    # safety & account
    path("guidelines/", sf.guidelines, name="guidelines"),
    path("report/<int:user_id>/", sf.report, name="report"),
    path("block/<int:user_id>/", sf.block, name="block"),
    path("unblock/<int:user_id>/", sf.unblock, name="unblock"),
    path("account/", sf.account, name="account"),
    path("account/delete/", sf.delete_account, name="delete_account"),
    # admin panel
    path("panel/", pn.dashboard, name="panel"),
    path("panel/admissions/", pn.admissions, name="panel_admissions"),
    path("panel/admissions/upload/", pn.admissions_upload, name="panel_upload"),
    path("panel/admissions/add/", pn.admissions_add, name="panel_add"),
    path("panel/admissions/template.csv", pn.admissions_template, name="panel_template"),
    path("panel/admissions/remove-samples/", pn.admissions_remove_samples, name="panel_remove_samples"),
    path("panel/admissions/<int:pk>/delete/", pn.admissions_delete, name="panel_delete"),
    path("panel/users/", pn.users, name="panel_users"),
    path("panel/users/<int:user_id>/", pn.user_detail, name="panel_user"),
    path("panel/users/<int:user_id>/action/", pn.user_action, name="panel_user_action"),
    path("panel/reports/", pn.reports, name="panel_reports"),
    path("panel/reports/<int:pk>/", pn.report_action, name="panel_report_action"),
]
