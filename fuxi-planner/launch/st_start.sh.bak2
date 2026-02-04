#!/bin/bash

{
	bash -lc "roslaunch fuxi-planner cc_pp_start.launch"
}&
sleep 10s
{
	bash -lc "roslaunch fuxi-planner map_ccst.launch"
}&
sleep 5s
{
	bash -lc "roslaunch fuxi-planner program_flyonce.launch"
}


