from os import listdir
from os.path import isfile, join


def replace_all_mermaids_in_readme():
    """README string processor to replace all mermaid diagrams and other docu parts in the README template with the actual content of the files."""
    with open('docu/README_template.md', 'r') as f:
            readme = f.read()
    mypath = "docu"
    for file in listdir(mypath):
        if file.endswith(".mmd"):
            with open(join(mypath, file), 'r') as f:
                mermaid = f.read()
            replace_string = "%%%" + file + "###"
            readme = readme.replace(replace_string, mermaid)

    my_list = ["ad", "letter", "linked", "jobsearch", "how_to"]
    for item in my_list:
        with open(join(mypath, item + ".md"), 'r') as f:
            docu = f.read()
        replace_string = "%%%" + item + "%%%"
        readme = readme.replace(replace_string, docu)
    with open('README.md', 'w') as f:
        f.write(readme)