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

from configurations.api import api
from users.serializers import UserSerializer
from users.serializers.nested import UserNestedSerializer


def test_nested_user_keeps_five_fields():
    assert set(UserNestedSerializer.model_fields) == {
        "id", "username", "full_name", "color", "email"
    }
    assert issubclass(UserSerializer, UserNestedSerializer)
    assert set(UserSerializer.model_fields) == set(UserNestedSerializer.model_fields) | {"lang"}


def test_profile_openapi_contract():
    schema = api.get_openapi_schema()
    profile = schema["components"]["schemas"]["UserSerializer"]
    expected = {"id", "username", "fullName", "color", "email", "lang"}
    assert set(profile["properties"]) == expected
    assert set(profile["required"]) == expected
    assert profile["properties"]["color"]["type"] == "integer"
    assert profile["properties"]["email"]["format"] == "email"
    for path, method in [("/api/v1/users", "post"), ("/api/v1/users/me", "get"), ("/api/v1/users/me", "put")]:
        response = schema["paths"][path][method]["responses"][200]
        assert "UserSerializer" in str(response["content"]["application/json"]["schema"])
