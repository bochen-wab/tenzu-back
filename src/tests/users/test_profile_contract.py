# -*- coding: utf-8 -*-
# Copyright (C) 2024-2026 BIRU
#
# This file is part of Tenzu.
#
# Tenzu is free software: you can redistribute it and/or modify it
# under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
# See the GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.
#
# You can contact BIRU at ask@biru.sh

from base64 import urlsafe_b64encode

import pytest
from django.test import override_settings

from configurations.conf.auth import LDAPActivation
from tests.utils import factories as f
from users.models import User

pytestmark = pytest.mark.django_db


def assert_profile(response, user, *, full_name, lang):
    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "id": urlsafe_b64encode(user.id.bytes).decode("ascii").rstrip("="),
            "username": user.username,
            "fullName": full_name,
            "color": user.color,
            "email": user.email,
            "lang": lang,
        }
    }
    assert type(response.json()["data"]["color"]) is int


async def test_profile_anonymous(client):
    response = await client.get("/users/me")
    assert response.status_code == 401
    assert response.json() == {"detail": "Unauthorized"}


async def test_profile_read(client):
    user = await f.create_user(full_name="Ada Lovelace", color=3, lang="ES-ES")
    client.login(user)
    assert_profile(await client.get("/users/me"), user, full_name="Ada Lovelace", lang="es-es")


async def test_profile_update_and_read_back(client):
    user = await f.create_user(full_name="Before", lang="en-us")
    client.login(user)
    data = {"fullName": "Ada Lovelace", "lang": "es-es"}
    response = await client.put("/users/me", json=data)
    assert_profile(response, user, full_name="Ada Lovelace", lang="es-es")
    await user.arefresh_from_db()
    assert (user.full_name, user.lang) == ("Ada Lovelace", "es-es")
    assert_profile(await client.get("/users/me"), user, full_name="Ada Lovelace", lang="es-es")


async def test_profile_registration(client):
    response = await client.post("/users", json={
        "email": "profile.contract@example.com",
        "fullName": "Ada Lovelace",
        "color": 8,
        "password": "correctP4ssword%",
        "acceptTermsOfService": True,
        "acceptPrivacyPolicy": True,
        "lang": "es-es",
    })
    assert response.status_code == 200
    user = await User.objects.aget(email="profile.contract@example.com")
    assert_profile(response, user, full_name="Ada Lovelace", lang="es-es")


@override_settings(AUTH_LDAP_ACTIVATION=LDAPActivation.ONLY_USE)
async def test_profile_ldap_password_rejected(client):
    user = await f.create_user()
    original_password = user.password
    client.login(user)
    response = await client.put("/users/me", json={"password": "new_pass"})
    assert response.status_code == 403
    await user.arefresh_from_db()
    assert user.password == original_password


async def test_profile_invalid_name_rejected(client):
    user = await f.create_user(full_name="Before")
    client.login(user)
    response = await client.put("/users/me", json={"fullName": {"invalid": True}})
    assert response.status_code == 422
    await user.arefresh_from_db()
    assert user.full_name == "Before"
