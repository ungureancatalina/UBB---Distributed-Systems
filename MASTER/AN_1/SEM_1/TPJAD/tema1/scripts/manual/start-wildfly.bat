@echo off
title WILDFLY 8083
cd /d "C:\Users\ungur\OneDrive\Desktop\facultate_materiale\sem1\tpjad\tema1\servers\wildfly-35.0.0.Final\bin"
call "C:\Users\ungur\OneDrive\Desktop\facultate_materiale\sem1\tpjad\tema1\servers\wildfly-35.0.0.Final\bin\standalone.bat" "-Djboss.socket.binding.port-offset=3"
