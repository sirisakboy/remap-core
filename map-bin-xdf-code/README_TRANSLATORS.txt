# TunerPro Translation Guide
# ===========================
#
# Thank you for helping translate TunerPro!
#
# ## How to create a new translation
#
# 1. Copy the file "en.txt" (English) from this folder
# 2. Rename the copy using your language code:
#      de.txt  = German
#      fr.txt  = French
#      es.txt  = Spanish
#      pt.txt  = Portuguese
#      it.txt  = Italian
#      ja.txt  = Japanese
#      zh.txt  = Chinese
#      ko.txt  = Korean
#      ru.txt  = Russian
#      nl.txt  = Dutch
#      pl.txt  = Polish
#      sv.txt  = Swedish
#      ... (any ISO 639-1 two-letter code)
#
# 3. Open your new file in any text editor (Notepad, Notepad++, etc.)
# 4. Replace the text on the RIGHT side of each = sign with your translation
# 5. Do NOT change the text on the LEFT side (those are the string keys)
# 6. Save the file and place it in the "lang" folder next to TunerPro.exe
# 7. In TunerPro, change the language setting and restart
#
#
# ## File format rules
#
# - Each line is: Key = Translated Text
# - Lines starting with # are comments (ignored by the program)
# - Blank lines are ignored
# - Escape sequences:
#     \n  = newline (line break within the text)
#     \t  = tab character (used in menu items before keyboard shortcuts)
#     \\  = literal backslash
#
#
# ## Special characters to preserve
#
# - & (ampersand) in menu text defines a keyboard accelerator:
#     &File  means the "F" is underlined and Alt+F opens the menu
#     You can move & to a different letter in your translation,
#     but don't remove it.
#
# - \t (tab) separates menu text from its keyboard shortcut:
#     &Open Bin...\tCtrl + O
#     Translate the text before \t. The shortcut after \t is ignored: TunerPro
#     always shows the real (possibly customized) shortcut, so it may be left
#     as-is or omitted.
#
# - %s, %d, %u, %x are format placeholders:
#     They get replaced with values at runtime.
#     Keep them in the same order in your translation.
#
# - && (double ampersand) displays a literal & character.
#
#
# ## Partial translations are OK!
#
# You don't have to translate every string. If a string is missing from
# your language file, TunerPro will fall back to English for that string.
# Start with the most visible strings (menus, common dialogs) and add
# more over time.
#
#
# ## Testing your translation
#
# 1. Place your .txt file in the "lang" folder
# 2. Edit TunerPro's settings file and set "language" to your code
#    (e.g., "de" for German)
# 3. Restart TunerPro
# 4. Check menus and dialogs for your translated text
#
#
# ## Using the translation tool (recommended)
#
# Open "tools/translate.html" (in the lang folder) in any web browser. It runs
# entirely offline in your browser; nothing is uploaded.
#
# 1. Choose en.txt (English template) and the language file you are working on,
#    or type a new language code and press Create.
# 2. Tabs show what needs work:
#      New       - strings added to TunerPro since your file was made. The English
#                  text is a placeholder until you translate it.
#      Changed   - the English wording changed; check your translation.
#      Obsolete  - strings TunerPro no longer uses (removed when you save).
# 3. Type translations under the English text. The tool warns if %s/%d placeholders,
#    or the & accelerator no longer match the English.
# 4. Leave "Save file as" set to UTF-8. TunerPro reads language files as UTF-8, so
#    every language and character can be stored. Language files made earlier in a
#    Windows code page (Windows-1252, Windows-1251, Shift_JIS...) are still
#    recognized when you open them, and are converted to UTF-8 when you save.
# 5. Press Save file and send the file back to the TunerPro developer.
#
# In a language file you may see comment lines before a string:
#   #@NEW                 untranslated; the line below is the English placeholder
#   #@CHANGED <old text>  English changed; the line below is your old translation
# They are ignored by TunerPro. The tool removes them once you translate/confirm.
# Do not add or remove them by hand.
#
#
# ## Questions?
#
# Contact the TunerPro developer with any questions about the translation
# process or if you find strings that need to be added to the language file.
