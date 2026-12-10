<?php
/** Example only: invented values, never used anywhere. */
define( 'DB_NAME', 'example_wp' );
define( 'DB_USER', 'example_wp_user' );
define( 'DB_PASSWORD', 'example-not-a-real-password-123' );
define( 'DB_HOST', 'localhost' );

define( 'AUTH_KEY', 'PtY|gj&mU=h#Bel31iEl(2h-pC<<=h_=YgCf)rL1s*p_N).xn=_>yVm(i-h}A@.&' );
define( 'SECURE_AUTH_KEY', '2O7=6UMFxFk_M^@R5K]jp$1vRt!1f:j)_OR?S[@=6ilI8:ihN~_.5KX:Sc7Tv{o@' );
define( 'LOGGED_IN_KEY', 'hBKqFYY@kv5Z(Jr3(J1T.WDtkwtD;Db!+xHKas1&V{-Oq?$}|,g6.)YYZYn9>Zhy' );
define( 'NONCE_KEY', 'iA4uoR[gna-t&mU{djA{Wt>GS]U8po!799NksnRH9?u%cA^Us?*d^M~lH%UvTC&*' );
define( 'AUTH_SALT', '#Q>C{yEZDz%@TddJ8Hy?]S5SUkCnD8zRA9}{a9|S~k;pXz9w3>QlY7Zkuvqdt+7|' );
define( 'SECURE_AUTH_SALT', 's{[8;St((qcb|n^r3yBdGBL#E+PH*1qhT6;=%1#q&t^$c4x]atws8}p)hP.%^)9n' );
define( 'LOGGED_IN_SALT', ')hFyJfm#5)di4P{#]$z?J5$&9#F%H)z5r1pY4Oj:E2jB:Mpt~;UsGr7CmY!u:Cu3' );
define( 'NONCE_SALT', '$ZR1zTOlUcR(64cXQ%}L$ioDnkHIfxIq2,HZt&$_@PlJh?x2jIc>lHk]CiHp6bR(' );

$table_prefix = 'x7k2_';

define( 'WP_ENVIRONMENT_TYPE', 'production' );
define( 'WP_DEBUG', false );
define( 'DISALLOW_FILE_EDIT', true );
define( 'FORCE_SSL_ADMIN', true );

if ( ! defined( 'ABSPATH' ) ) {
	define( 'ABSPATH', __DIR__ . '/' );
}
require_once ABSPATH . 'wp-settings.php';
