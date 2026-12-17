# xl-Pipette: build the translations and install the program.
#
#   make           compile po/*.po and write the menu entry with its translations
#   make pot       update po/xl-pipette.pot from the source (after changing any text)
#   make install   copy everything into $(DESTDIR)$(PREFIX); debian/rules runs this
#   make check     run the tests (the window tests need a display, the eyedropper tests a D-Bus session)
#   make clean     remove what make built

APP_ID  = io.github.xlcheese.XlPipette
DOMAIN  = xl-pipette
VERSION = $(shell sed -n '1s/.*(\(.*\)).*/\1/p' debian/changelog)
PREFIX ?= /usr

PROGRAM = usr/lib/xl-pipette
SOURCES = $(sort $(wildcard $(PROGRAM)/*.py))
ICONS   = $(sort $(wildcard $(PROGRAM)/icons/*.svg))
DESKTOP = usr/share/applications/$(APP_ID).desktop
LOCALE  = usr/share/locale
# po/LINGUAS's language codes, without its comments (no "#" here: macOS's make 3.81 takes it as one)
LANGUAGES = $(shell grep '^[[:space:]]*[a-z]' po/LINGUAS)
MO_FILES  = $(foreach lang,$(LANGUAGES),$(LOCALE)/$(lang)/LC_MESSAGES/$(DOMAIN).mo)
ICON_SIZES = 16x16 22x22 24x24 32x32 48x48 64x64
# the menu entry's words that are translated (its Name, xl-Pipette, is not)
DESKTOP_KEYWORDS = --keyword= --keyword=GenericName --keyword=Comment --keyword=Keywords

all: $(MO_FILES) $(DESKTOP)

$(LOCALE)/%/LC_MESSAGES/$(DOMAIN).mo: po/%.po
	mkdir -p $(dir $@)
	msgfmt --check --output-file=$@ $<

$(DESKTOP): data/$(APP_ID).desktop.in $(wildcard po/*.po)
	mkdir -p $(dir $@)
	msgfmt --desktop $(DESKTOP_KEYWORDS) --template=$< -d po --output-file=$@

POT_HEADER = --package-name=xl-Pipette --package-version=$(VERSION) --copyright-holder="Wesley Hayslip" \
	--msgid-bugs-address=https://github.com/xlcheese/xlpipette/issues

pot:
	xgettext --language=Python --from-code=UTF-8 --keyword=_ --keyword=N_ --add-comments=Translators \
		$(POT_HEADER) --output=po/$(DOMAIN).pot $(SOURCES)
	xgettext --language=Desktop $(DESKTOP_KEYWORDS) --add-comments=Translators --join-existing \
		$(POT_HEADER) --output=po/$(DOMAIN).pot data/$(APP_ID).desktop.in
	for po in $(wildcard po/*.po); do msgmerge --quiet --update --backup=none $$po po/$(DOMAIN).pot; done

install: all
	install -d $(DESTDIR)$(PREFIX)/bin
	sed 's|/usr/lib/xl-pipette/|$(PREFIX)/lib/xl-pipette/|' usr/bin/xl-pipette > $(DESTDIR)$(PREFIX)/bin/xl-pipette
	chmod 755 $(DESTDIR)$(PREFIX)/bin/xl-pipette
	install -d $(DESTDIR)$(PREFIX)/lib/xl-pipette/icons
	install -m644 $(SOURCES) $(DESTDIR)$(PREFIX)/lib/xl-pipette/
	install -m644 $(ICONS) $(DESTDIR)$(PREFIX)/lib/xl-pipette/icons/
	install -Dm644 $(DESKTOP) $(DESTDIR)$(PREFIX)/share/applications/$(APP_ID).desktop
	install -Dm644 usr/share/metainfo/$(APP_ID).metainfo.xml $(DESTDIR)$(PREFIX)/share/metainfo/$(APP_ID).metainfo.xml
	install -Dm644 usr/share/man/man1/xl-pipette.1 $(DESTDIR)$(PREFIX)/share/man/man1/xl-pipette.1
	install -Dm644 usr/share/icons/hicolor/scalable/apps/$(APP_ID).svg \
		$(DESTDIR)$(PREFIX)/share/icons/hicolor/scalable/apps/$(APP_ID).svg
	for size in $(ICON_SIZES); do \
		install -Dm644 usr/share/icons/hicolor/$$size/apps/$(APP_ID).png \
			$(DESTDIR)$(PREFIX)/share/icons/hicolor/$$size/apps/$(APP_ID).png; \
	done
	# Software Manager looks for an apt package's icon by the package's name, not the app ID
	install -Dm644 usr/share/icons/hicolor/scalable/apps/$(APP_ID).svg $(DESTDIR)$(PREFIX)/share/pixmaps/$(DOMAIN).svg
	for lang in $(LANGUAGES); do \
		install -Dm644 $(LOCALE)/$$lang/LC_MESSAGES/$(DOMAIN).mo \
			$(DESTDIR)$(PREFIX)/share/locale/$$lang/LC_MESSAGES/$(DOMAIN).mo; \
	done

check:
	dbus-run-session -- xvfb-run -a python3 -m unittest discover -s tests

clean:
	rm -rf $(LOCALE) usr/share/applications
	find . -name __pycache__ -prune -exec rm -rf {} +

.PHONY: all pot install check clean
