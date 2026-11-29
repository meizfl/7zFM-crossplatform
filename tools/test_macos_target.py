#!/usr/bin/env python3
"""A build-command tool version is not an OS deployment target."""
from check_macos_target import minimum_versions,version
build='''Load command 10
      cmd LC_BUILD_VERSION
  cmdsize 32
 platform 1
    minos 11.0
      sdk 15.5
   ntools 1
     tool 3
  version 1167.5
Load command 11
      cmd LC_SOURCE_VERSION
  version 26.6
'''
legacy='''Load command 9
      cmd LC_VERSION_MIN_MACOSX
  cmdsize 16
  version 10.12
      sdk 15.5
'''
assert minimum_versions(build)==['11.0']
assert minimum_versions(legacy)==['10.12']
assert minimum_versions(build+legacy)==['11.0','10.12']
assert not all(version(v)<=version('10.12') for v in minimum_versions(build))
assert minimum_versions('Load command 1\n cmd LC_SOURCE_VERSION\n version 1.2\n')==[]
print('PASS: Mach-O deployment parsing excludes SDK, linker and source versions; rejects newer OS minimum')
