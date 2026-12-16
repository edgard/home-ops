\getenv password DOOP_PASSWORD
CREATE ROLE doop LOGIN PASSWORD :'password';
CREATE DATABASE doop OWNER doop;
