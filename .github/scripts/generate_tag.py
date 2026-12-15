#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright 2020-2023 Efabless Corporation
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import datetime
import re
import subprocess
from gh import gh

new_tag = "NO_NEW_TAG"

print("Getting latest release index…")

print("Getting the latest tag…")

# The dated SKY130 series has its own release history. A separately published
# IHP macro bundle may tag the same commit before the SKY130 build finishes.
dated_tags = [
    (commit, name.removesuffix("^{}"))
    for commit, name in gh.dffram.tags
    if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}(?:r\d+)?", name.removesuffix("^{}"))
]
tags = {name for _, name in dated_tags}
already_released = (
    dated_tags
    and int(
        subprocess.check_output(
            ["git", "rev-list", "--count", f"{dated_tags[-1][0]}..HEAD"]
        )
    )
    == 0
)

if already_released:
    print("No new commits. A tag will not be created.")
else:
    now = datetime.datetime.now()

    time = now.strftime("%Y.%m.%d")
    new_tag = time
    release_counter = 0
    while new_tag in tags:
        release_counter += 1
        new_tag = f"{time}r{release_counter}"

    print("Naming new tag %s." % new_tag)

gh.export_env("NEW_TAG", new_tag)
