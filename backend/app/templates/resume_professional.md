<!--
Welcome to resume.lol!

This is the template you can use to get started.

Full credit for this template goes to Jake. Original template is in LaTeX here:

https://www.overleaf.com/latex/templates/jakes-resume/syzfjbzwjncs

------

Easily remove personal info by using a variable follow with a second value and "||":

@NAME=Real Name||Hidden Name

and change @REDACTED to be true

@REDACTED=true
-->
@REDACTED=false
@NAME=((( profile.first_name ))) ((( profile.last_name )))||Hidden Name
@EMAIL=((( profile.email )))||hidden@email.com
@PHONE=((( profile.phone or '' )))||hidden phone
@LINKEDIN=((( profile.linkedin_url or '' )))||linkedin.com/in/hidden
@GITHUB=((( profile.github_url or '' )))||hidden

# {NAME}

<div class="section headerInfo">

- {PHONE}
- [{EMAIL}](mailto:{EMAIL})
- [linkedin.com/in/{LINKEDIN}](https://linkedin.com/in/{LINKEDIN})
- [github.com/{GITHUB}](https://github.com/{GITHUB})

</div>

## Education


((* if education *))
((* for edu in education *))
### ((( edu.institution ))) <span class="spacer"></span><span class="normal">((( edu.date_range )))</span>

#### ((( edu.degree )))((* if edu.field_of_study *)), ((( edu.field_of_study )))((* endif *))<span class="spacer"></span>((( edu.location or '' )))
((* endfor *))
((* endif *))

## Experience

((* if experiences *))
((* for exp in experiences *))
### ((( exp.job_title ))) <span class="spacer"></span><span class="normal"> ((( exp.date_range ))) </span>

#### ((( exp.company_name ))) <span class="spacer"></span> ((( exp.location or '' )))

((* if exp.bullets *))
((* for bullet in exp.bullets *))
- ((( bullet.text )))
((* endfor *))
((* endif *))

((* endfor *))
((* endif *))

## Projects
((* if projects *))
((* for proj in projects *))
### ((* if proj.url *))[((( proj.name )))](((( proj.url ))))((* else *))((( proj.name )))((* endif *))<span class="tech-stack">&nbsp;| *(((( proj.tech_stack | join(', ') ))))*</span><span class="spacer"></span><span class="normal">((( proj.date_range or '' )))</span>

- ((* if proj.bullets *))(( proj.bullets | map(attribute='text') | list | join('\n- ') ))((* endif *))

((* endfor *))
((* endif *))

## Technical Skills

((* if skills *))
((* for category, skill_list in skills.items() *))
<span class="indent"></span>**((( category )))**: ((( skill_list | join(', ') )))
((* endfor *))
((* endif *))

## Achievements

((* if achievements *))
((* for ach in achievements *))
### ((( ach.title ))) <span class="spacer"></span><span class="normal">((( ach.achieved_date or '' )))</span>

((* if ach.bullets *))
((* for b in ach.bullets *))
- ((( b )))
((* endfor *))
((* elif ach.description *))
- ((( ach.description )))
((* endif *))
((* endfor *))
((* endif *))

/* You can poke around this CSS if you want to customize your formatting / styling further */
/* You can even import custom fonts! */

@import url('https://www.resume.lol/fonts/cm/fonts.css');

/* meta */
body {
    font-family: "Computer Modern Serif", serif;
    font-size: 11pt;
    font-weight: 500;
}

.spacer {
    margin: 0px auto;
}

/* styling content */
h1, h2, h3, h4, p, a, li {
    color: black;
}

h2 {
    padding: 0;
    margin-bottom: 5pt;
    margin-top: 5pt;
}

h3, h4 {
    margin: 0;
    margin-left: 0.15in;
}

h1 {
    color: black;
    text-align: center;
    font-size: 26pt;
    margin: 0;
    padding: 0;
    margin-top: -0.1in;
}

h2 {
    border-bottom: 1px solid #000000;
    text-transform: uppercase;
    font-size: 11pt;
    font-weight: normal;
}

h2::first-letter {
    font-size: 14pt;
}

h3 {
    display: flex;
    font-size: 11pt;
    padding: 0;
    justify-content: space-between;

}

.indent {
    margin-left: 0.15in;
}

.tech-stack {
    font-style: normal;
    font-weight: normal;
}

h4 {
    display: flex;
    font-size: 11pt;
    font-weight: normal;
    font-style: italic;
    padding: 0;
    margin-top: 0;
    margin-bottom: 0;
    justify-content: space-between;
}

p {
    margin: 0;
    padding: 0;
}

a {
    color: black;
    text-underline-offset: 4px;
}

ul {
    margin: 1pt 0;
    margin-left: 0.3in;
    padding-left: 24px;
    padding-right: 24px;
    font-size: 11pt;
    
}
ul > li {
    margin-bottom: 1pt;
}

ul > li:first-child {
    padding-top: -4px;
}

ul > li:last-child {
    margin-bottom: 5pt;
}


/* header info content */
.headerInfo > ul {
    display: flex;
    text-align: center;
    justify-content: center;
    margin: 0px auto 0pt !important;
    margin-top: -1pt;
    padding: 0;
}

.headerInfo > ul > li {
    display: inline;
    white-space: pre;
    list-style-type: none;
}

.headerInfo > ul > li:not(:last-child) {
    margin-right: 8px;
}

.headerInfo > ul > li:not(:last-child):after {
    content: "|";
    margin-left: 8px;
}
@page {
  size: letter;
  margin: 0.5in;
}
