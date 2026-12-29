# lampctl commands

Every command takes the lamp's name from `lamps.toml` first: `lampctl desk on`.

## on

    lampctl LAMP on

Turn the lamp on.

## off

    lampctl LAMP off

Turn the lamp off.

## color

    lampctl LAMP color RED GREEN BLUE

Set the lamp's colour.

## schedule

    lampctl LAMP schedule HOUR MINUTE

Turn the lamp on at a set time each day.

## scene

    lampctl LAMP scene SLOT

Recall one of the eight scenes stored on the lamp.

## alarm

    lampctl LAMP alarm HOUR MINUTE

Flash the lamp at a set time, once.

## fade

    lampctl LAMP fade LEVEL SECONDS

Fade to a brightness over a number of seconds.

## strobe

    lampctl LAMP strobe HERTZ

Flash the lamp at a fixed rate until the next command.

## timer

    lampctl LAMP timer MINUTES

Turn the lamp off after a number of minutes.

## group

    lampctl LAMP group NUMBER

Put the lamp in a group that switches together.

## rename

    lampctl LAMP rename NAME

Change the name the lamp shows on the network.

## backup

    lampctl LAMP backup PATH

Save the lamp's settings to a file.

## restore

    lampctl LAMP restore PATH

Load the lamp's settings from a file.

## firmware

    lampctl LAMP firmware PATH

Send a firmware image to the lamp.

## calibrate

    lampctl LAMP calibrate RED GREEN BLUE

Correct the lamp's white point, one gain per channel.
