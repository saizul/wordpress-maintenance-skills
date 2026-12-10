<?php
/** Example only: invented values. */
define( 'DB_NAME', 'example_wp' );
define( 'DB_USER', 'root' );
define( 'DB_PASSWORD', '' );
define( 'DB_HOST', 'localhost' );

define( 'AUTH_KEY',         'put your unique phrase here' );
define( 'SECURE_AUTH_KEY',  'put your unique phrase here' );
define( 'LOGGED_IN_KEY',    'short' );
define( 'NONCE_KEY',        'short' );
define( 'AUTH_SALT',        'Ab3$kLm9!pQr7@Xy2#Wz5^Tu8&Vn1*Gh4(Jd6)Ks0-Lf=Op+Qs[Rt]' );
define( 'SECURE_AUTH_SALT', 'Ab3$kLm9!pQr7@Xy2#Wz5^Tu8&Vn1*Gh4(Jd6)Ks0-Lf=Op+Qs[Rt]' );
// define( 'LOGGED_IN_SALT', 'commented out does not count' );

$table_prefix = 'wp_';

define( 'WP_DEBUG', true );
define( 'WP_DEBUG_LOG', true );
define( 'AUTOMATIC_UPDATER_DISABLED', true );
define( 'FORCE_SSL_ADMIN', false );

if ( ! defined( 'ABSPATH' ) ) {
	define( 'ABSPATH', __DIR__ . '/' );
}
require_once ABSPATH . 'wp-settings.php';
