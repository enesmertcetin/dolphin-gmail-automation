# Host: localhost  (Version 8.0.17)
# Date: 2025-08-02 13:37:48
# Generator: MySQL-Front 6.0  (Build 2.20)


#
# Structure for table "hesaplar"
#

DROP TABLE IF EXISTS `hesaplar`;
CREATE TABLE `hesaplar` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `cookie` longtext,
  `link` longtext,
  `mail` varchar(255) DEFAULT NULL,
  `kullanim` int(11) DEFAULT '0',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=456 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

#
# Data for table "hesaplar"
#

