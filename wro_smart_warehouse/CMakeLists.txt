cmake_minimum_required(VERSION 3.8)
project(wro_smart_warehouse)

find_package(ament_cmake REQUIRED)
find_package(ament_cmake_python REQUIRED)

# Python module: config loading, random layouts, SDF writing.
ament_python_install_package(${PROJECT_NAME})

install(DIRECTORY config launch media
  DESTINATION share/${PROJECT_NAME})

install(PROGRAMS scripts/generate_world scripts/verify_sim
  DESTINATION lib/${PROJECT_NAME})

if(BUILD_TESTING)
  find_package(ament_cmake_pytest REQUIRED)
  ament_add_pytest_test(test_field test/test_field.py TIMEOUT 180)
endif()

ament_package()
