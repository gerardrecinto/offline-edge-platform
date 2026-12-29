cmake_minimum_required(VERSION 3.20)
project(edge_agent CXX)
set(CMAKE_CXX_STANDARD 17)
find_package(PkgConfig REQUIRED)
pkg_check_modules(DEPS REQUIRED IMPORTED_TARGET grpc++ protobuf sqlite3)
set(GEN ${CMAKE_BINARY_DIR}/gen)
file(MAKE_DIRECTORY ${GEN})
find_program(PLUGIN grpc_cpp_plugin REQUIRED)
add_custom_command(
  OUTPUT ${GEN}/edge.pb.cc ${GEN}/edge.grpc.pb.cc
  COMMAND protoc -I ${PROTO_DIR} --cpp_out=${GEN} --grpc_out=${GEN} --plugin=protoc-gen-grpc=${PLUGIN} edge.proto
  DEPENDS ${PROTO_DIR}/edge.proto)
add_executable(edge-agent agent.cpp ${GEN}/edge.pb.cc ${GEN}/edge.grpc.pb.cc)
target_include_directories(edge-agent PRIVATE ${GEN})
target_link_libraries(edge-agent PRIVATE PkgConfig::DEPS)
target_compile_options(edge-agent PRIVATE -Wall -Wextra)
